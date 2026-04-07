from __future__ import annotations

from pathlib import Path

import reflex as rx

from rine.pantry_logic import (
    DEFAULT_DB_PATH,
    add_pantry_item,
    find_pantry_match_recipes,
    initialize_database,
    list_pantry_items,
)
from rine.scraper import scrape_recipe_text


initialize_database(DEFAULT_DB_PATH)


class State(rx.State):
    recipe_url: str = ""
    pantry_input: str = ""
    pantry_items: list[str] = list_pantry_items(DEFAULT_DB_PATH)
    scrape_output: str = ""
    recipe_matches: list[str] = []

    def set_recipe_url(self, value: str) -> None:
        self.recipe_url = value

    def set_pantry_input(self, value: str) -> None:
        self.pantry_input = value

    def run_scraper(self) -> None:
        if not self.recipe_url:
            self.scrape_output = "Enter a recipe URL first."
            return

        try:
            payload = scrape_recipe_text(self.recipe_url)
            self.scrape_output = payload["ingredients_text"]
        except Exception as exc:
            self.scrape_output = f"Scrape failed: {exc}"

    def add_pantry_item_action(self) -> None:
        item = self.pantry_input.strip().lower()
        if not item:
            return
        add_pantry_item(item, DEFAULT_DB_PATH)
        self.pantry_items = list_pantry_items(DEFAULT_DB_PATH)
        self.pantry_input = ""

    def refresh_matches(self) -> None:
        rows = find_pantry_match_recipes(DEFAULT_DB_PATH, allow_one_off=True)
        self.recipe_matches = [
            f"{row['title']} | missing: {row['missing_count']} | {row['source_url']}"
            for row in rows
        ]


def scraper_tab() -> rx.Component:
    return rx.vstack(
        rx.heading("Recipe Scraper", size="6"),
        rx.input(
            placeholder="Paste a recipe URL",
            value=State.recipe_url,
            on_change=State.set_recipe_url,
            width="100%",
        ),
        rx.button("Scrape Ingredients", on_click=State.run_scraper),
        rx.text_area(value=State.scrape_output, read_only=True, min_height="320px", width="100%"),
        spacing="4",
        width="100%",
    )


def pantry_tab() -> rx.Component:
    return rx.vstack(
        rx.heading("My Pantry", size="6"),
        rx.hstack(
            rx.input(
                placeholder="Add pantry item",
                value=State.pantry_input,
                on_change=State.set_pantry_input,
                width="100%",
            ),
            rx.button("Add", on_click=State.add_pantry_item_action),
            width="100%",
        ),
        rx.button("Refresh Recipe Matches", on_click=State.refresh_matches),
        rx.divider(),
        rx.heading("Pantry Items", size="4"),
        rx.foreach(State.pantry_items, lambda item: rx.badge(item)),
        rx.heading("Recipe Matches", size="4"),
        rx.foreach(State.recipe_matches, lambda item: rx.text(item)),
        spacing="4",
        width="100%",
    )


def index() -> rx.Component:
    return rx.container(
        rx.vstack(
            rx.heading("Recipe Intelligence & Nutrition Engine", size="8"),
            rx.tabs.root(
                rx.tabs.list(
                    rx.tabs.trigger("Scraper", value="scraper"),
                    rx.tabs.trigger("My Pantry", value="pantry"),
                ),
                rx.tabs.content(scraper_tab(), value="scraper"),
                rx.tabs.content(pantry_tab(), value="pantry"),
                default_value="scraper",
                width="100%",
            ),
            spacing="6",
            width="100%",
        ),
        padding="2rem",
        max_width="900px",
    )


app = rx.App()
app.add_page(index)
