"""SQLite schema helpers and pantry-to-recipe matching queries."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from rine.schema import Recipe


DEFAULT_DB_PATH = Path("data/rine.db")


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS recipes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    source_url TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS recipe_ingredients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id INTEGER NOT NULL,
    ingredient_name TEXT NOT NULL,
    quantity REAL,
    unit TEXT,
    usda_id TEXT,
    FOREIGN KEY (recipe_id) REFERENCES recipes(id)
);

CREATE TABLE IF NOT EXISTS user_pantry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ingredient_name TEXT NOT NULL UNIQUE
);
"""


def get_connection(db_path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.commit()


def add_pantry_item(item_name: str, db_path: str | Path = DEFAULT_DB_PATH) -> None:
    cleaned_name = item_name.strip().lower()
    if not cleaned_name:
        return
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO user_pantry (ingredient_name) VALUES (?)",
            (cleaned_name,),
        )
        conn.commit()


def list_pantry_items(db_path: str | Path = DEFAULT_DB_PATH) -> list[str]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT ingredient_name FROM user_pantry ORDER BY ingredient_name ASC"
        ).fetchall()
        return [row["ingredient_name"] for row in rows]


def save_recipe(recipe: Recipe, db_path: str | Path = DEFAULT_DB_PATH) -> int:
    with get_connection(db_path) as conn:
        existing = conn.execute(
            "SELECT id FROM recipes WHERE source_url = ?",
            (str(recipe.source_url),),
        ).fetchone()

        if existing:
            recipe_id = int(existing["id"])
            conn.execute(
                "UPDATE recipes SET title = ? WHERE id = ?",
                (recipe.title, recipe_id),
            )
            conn.execute(
                "DELETE FROM recipe_ingredients WHERE recipe_id = ?",
                (recipe_id,),
            )
        else:
            cursor = conn.execute(
                "INSERT INTO recipes (title, source_url) VALUES (?, ?)",
                (recipe.title, str(recipe.source_url)),
            )
            recipe_id = int(cursor.lastrowid)

        conn.executemany(
            """
            INSERT INTO recipe_ingredients (recipe_id, ingredient_name, quantity, unit, usda_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (
                    recipe_id,
                    ingredient.name.strip().lower(),
                    ingredient.quantity,
                    ingredient.unit,
                    ingredient.usda_id,
                )
                for ingredient in recipe.ingredients_list
            ],
        )
        conn.commit()
        return recipe_id


def count_saved_recipes(db_path: str | Path = DEFAULT_DB_PATH) -> int:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT COUNT(*) AS total FROM recipes").fetchone()
        return int(row["total"]) if row else 0


def find_pantry_match_recipes(
    db_path: str | Path = DEFAULT_DB_PATH,
    allow_one_off: bool = False,
) -> list[sqlite3.Row]:
    missing_limit = 1 if allow_one_off else 0
    query = """
    WITH pantry AS (
        SELECT LOWER(TRIM(ingredient_name)) AS ingredient_name
        FROM user_pantry
    ),
    recipe_missing AS (
        SELECT
            r.id,
            r.title,
            r.source_url,
            COUNT(*) AS total_required,
            SUM(
                CASE
                    WHEN LOWER(TRIM(ri.ingredient_name)) IN (SELECT ingredient_name FROM pantry) THEN 0
                    ELSE 1
                END
            ) AS missing_count
        FROM recipes r
        JOIN recipe_ingredients ri ON ri.recipe_id = r.id
        GROUP BY r.id, r.title, r.source_url
    )
    SELECT id, title, source_url, total_required, missing_count
    FROM recipe_missing
    WHERE missing_count <= ?
    ORDER BY missing_count ASC, total_required ASC, title ASC
    """
    with get_connection(db_path) as conn:
        return conn.execute(query, (missing_limit,)).fetchall()
