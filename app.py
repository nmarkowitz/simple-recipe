"""Reflex application shell for scraping recipes and managing pantry items."""

from __future__ import annotations

import reflex as rx

from rine.nutrition import get_closest_match
from rine.pantry_logic import (
    DEFAULT_DB_PATH,
    add_pantry_item,
    count_saved_recipes,
    find_pantry_match_recipes,
    initialize_database,
    list_pantry_items,
    save_recipe,
)
from rine.parser import parse_ingredients_with_llm
from rine.schema import Recipe
from rine.scraper import list_supported_sites, scrape_recipe_text


initialize_database(DEFAULT_DB_PATH)

SUPPORTED_SITES = list_supported_sites()
DEMO_RECIPE_URL = "https://www.allrecipes.com/recipe/24074/alysias-basic-meat-lasagna/"
DEMO_INGREDIENT = "spinach"
DEMO_PANTRY_ITEMS = ["olive oil", "onion", "garlic", "salt", "black pepper", "spinach"]


class State(rx.State):
    recipe_url: str = ""
    scrape_output: str = ""
    scrape_title: str = ""
    scrape_status: str = ""
    is_scraping: bool = False
    saved_recipe_count: int = count_saved_recipes(DEFAULT_DB_PATH)
    supported_site_count: int = len(SUPPORTED_SITES)

    ingredient_query: str = ""
    nutrition_output: str = ""

    pantry_input: str = ""
    pantry_items: list[str] = list_pantry_items(DEFAULT_DB_PATH)
    pantry_item_count: int = len(list_pantry_items(DEFAULT_DB_PATH))
    recipe_matches: list[str] = []
    recipe_match_count: int = 0

    def set_recipe_url(self, value: str) -> None:
        self.recipe_url = value

    def set_ingredient_query(self, value: str) -> None:
        self.ingredient_query = value

    def set_pantry_input(self, value: str) -> None:
        self.pantry_input = value

    def use_demo_recipe_url(self) -> None:
        self.recipe_url = DEMO_RECIPE_URL

    def use_demo_ingredient(self) -> None:
        self.ingredient_query = DEMO_INGREDIENT

    def seed_demo_pantry(self) -> None:
        for item in DEMO_PANTRY_ITEMS:
            add_pantry_item(item, DEFAULT_DB_PATH)
        self.refresh_pantry()

    def run_scraper(self):
        if not self.recipe_url.strip():
            self.scrape_title = "No URL provided"
            self.scrape_output = "Enter a recipe URL from a supported website first."
            self.scrape_status = "Waiting for a valid URL."
            return

        self.is_scraping = True
        self.scrape_title = "Working..."
        self.scrape_output = f"Starting scrape for {self.recipe_url.strip()}"
        self.scrape_status = "Operation started. Scraping recipe text now."
        yield

        try:
            payload = scrape_recipe_text(self.recipe_url.strip())
            self.scrape_title = str(payload["title"])
            self.scrape_output = "Scrape complete. Parsing ingredient text with the LLM."
            self.scrape_status = "Scrape finished. Parsing and saving now."
            yield

            ingredients = parse_ingredients_with_llm(str(payload["ingredients_text"]))
            recipe = Recipe(
                title=str(payload["title"]),
                source_url=str(payload["source_url"]),
                ingredients_list=ingredients,
            )
            recipe_id = save_recipe(recipe, DEFAULT_DB_PATH)
            self.scrape_title = recipe.title
            self.scrape_output = "\n".join(
                [
                    f"- {ingredient.quantity if ingredient.quantity is not None else '?'} "
                    f"{ingredient.unit or ''} {ingredient.name}".strip()
                    for ingredient in recipe.ingredients_list
                ]
            )
            self.scrape_status = (
                f"Operation finished. Scraped, parsed, and saved recipe #{recipe_id} with "
                f"{len(recipe.ingredients_list)} ingredients."
            )
            self.saved_recipe_count = count_saved_recipes(DEFAULT_DB_PATH)
        except Exception as exc:
            self.scrape_title = "Scrape failed"
            self.scrape_output = str(exc)
            self.scrape_status = "Operation finished with an error. The recipe was not saved."
        finally:
            self.is_scraping = False

    def lookup_nutrition(self) -> None:
        query = self.ingredient_query.strip()
        if not query:
            self.nutrition_output = "Enter an ingredient name first."
            return

        try:
            result = get_closest_match(query)
            self.nutrition_output = (
                f"Match: {result.get('description', 'Unknown')}\n"
                f"USDA ID: {result.get('usda_id', 'N/A')}\n"
                f"Calories: {result.get('calories', 0)}\n"
                f"Protein (g): {result.get('protein_g', 0)}\n"
                f"Carbs (g): {result.get('carbs_g', 0)}\n"
                f"Fat (g): {result.get('fat_g', 0)}"
            )
        except Exception as exc:
            self.nutrition_output = str(exc)

    def add_pantry_item_action(self) -> None:
        item = self.pantry_input.strip().lower()
        if not item:
            return
        add_pantry_item(item, DEFAULT_DB_PATH)
        self.refresh_pantry()
        self.pantry_input = ""

    def refresh_pantry(self) -> None:
        self.pantry_items = list_pantry_items(DEFAULT_DB_PATH)
        self.pantry_item_count = len(self.pantry_items)

    def refresh_matches(self) -> None:
        rows = find_pantry_match_recipes(DEFAULT_DB_PATH, allow_one_off=True)
        self.recipe_matches = [
            f"{row['title']} | missing: {row['missing_count']} | {row['source_url']}"
            for row in rows
        ]
        self.recipe_match_count = len(self.recipe_matches)
        self.saved_recipe_count = count_saved_recipes(DEFAULT_DB_PATH)


def stat_card(label: str, value: rx.Var | int | str, detail: str) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.text(label, size="2", color="gray"),
            rx.heading(value, size="7"),
            rx.text(detail, size="2"),
            spacing="1",
            align="start",
            width="100%",
        ),
        width="100%",
    )


def nav_link(label: str, href: str) -> rx.Component:
    return rx.link(label, href=href, weight="medium")


def nav_bar() -> rx.Component:
    return rx.hstack(
        rx.badge("RINE", size="3"),
        rx.hstack(
            nav_link("Scrape", "/"),
            nav_link("Nutrition", "/nutrition"),
            nav_link("Pantry", "/pantry"),
            nav_link("Sites", "/sites"),
            spacing="5",
        ),
        justify="between",
        align="center",
        width="100%",
    )


def hero_block(title: str, description: str) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.text("Recipe Intelligence & Nutrition Engine", size="2", color="gray"),
            rx.heading(title, size="8"),
            rx.text(description, size="3", color="gray"),
            spacing="3",
            align="start",
            width="100%",
        ),
        width="100%",
    )


def page_shell(title: str, description: str, *children: rx.Component) -> rx.Component:
    return rx.container(
        rx.vstack(
            nav_bar(),
            hero_block(title, description),
            rx.vstack(*children, spacing="4", width="100%"),
            spacing="5",
            width="100%",
        ),
        padding="2rem",
        max_width="1000px",
    )


def scrape_page() -> rx.Component:
    return page_shell(
        "Scrape and Save Recipes",
        "Use local browser automation for navigation, send only extracted text to the LLM, and save structured recipes into SQLite.",
        rx.hstack(
            stat_card("Saved recipes", State.saved_recipe_count, "Recipes currently stored in the local database."),
            stat_card("Supported sites", State.supported_site_count, "Domains currently configured in the scraper."),
            width="100%",
            spacing="4",
        ),
        rx.card(
            rx.vstack(
                rx.hstack(
                    rx.input(
                        placeholder="https://www.allrecipes.com/recipe/...",
                        value=State.recipe_url,
                        on_change=State.set_recipe_url,
                        width="100%",
                    ),
                    rx.button("Use Demo URL", on_click=State.use_demo_recipe_url, variant="outline"),
                    width="100%",
                ),
                rx.hstack(
                    rx.button(
                        rx.cond(State.is_scraping, "Working...", "Scrape, Parse, and Save"),
                        on_click=State.run_scraper,
                        width="240px",
                        disabled=State.is_scraping,
                    ),
                    rx.link("Browse supported sites", href="/sites"),
                    spacing="4",
                    align="center",
                ),
                rx.text(
                    "This flow stores the recipe after parsing ingredients into structured rows.",
                    size="2",
                    color="gray",
                ),
                spacing="3",
                width="100%",
            ),
            width="100%",
        ),
        rx.cond(
            State.scrape_status != "",
            rx.card(rx.text(State.scrape_status), width="100%"),
        ),
        rx.cond(
            State.scrape_title != "",
            rx.card(
                rx.vstack(
                    rx.heading(State.scrape_title, size="5"),
                    rx.text_area(
                        value=State.scrape_output,
                        read_only=True,
                        min_height="320px",
                        width="100%",
                    ),
                    rx.text(
                        "Only ingredient text is sent to the parser for token efficiency.",
                        size="2",
                        color="gray",
                    ),
                    spacing="3",
                    width="100%",
                ),
                width="100%",
            ),
        ),
    )


def nutrition_page() -> rx.Component:
    return page_shell(
        "Ingredient Nutrition Lookup",
        "Inspect a quick USDA match for a single ingredient while keeping the UI simple enough to explore.",
        rx.card(
            rx.vstack(
                rx.hstack(
                    rx.input(
                        placeholder="e.g. spinach, olive oil, chicken breast",
                        value=State.ingredient_query,
                        on_change=State.set_ingredient_query,
                        width="100%",
                    ),
                    rx.button("Use Demo Ingredient", on_click=State.use_demo_ingredient, variant="outline"),
                    rx.button("Lookup", on_click=State.lookup_nutrition),
                    width="100%",
                ),
                rx.text(
                    "USDA lookup is a direct search. Unit normalization into grams is still a later step.",
                    size="2",
                    color="gray",
                ),
                spacing="3",
                width="100%",
            ),
            width="100%",
        ),
        rx.card(
            rx.text_area(
                value=State.nutrition_output,
                read_only=True,
                min_height="260px",
                width="100%",
            ),
            width="100%",
        ),
    )


def pantry_page() -> rx.Component:
    pantry_badges = rx.flex(
        rx.foreach(State.pantry_items, lambda item: rx.badge(item, size="3")),
        wrap="wrap",
        spacing="2",
    )
    recipe_match_list = rx.vstack(
        rx.foreach(State.recipe_matches, lambda item: rx.text(item, width="100%")),
        align="start",
        width="100%",
    )
    return page_shell(
        "Pantry and Recipe Matching",
        "Track what is on hand, seed a few demo ingredients, and test subset-based recipe matching against saved recipes.",
        rx.hstack(
            stat_card("Pantry items", State.pantry_item_count, "Ingredients currently available in the pantry."),
            stat_card("Recipe matches", State.recipe_match_count, "Recipes missing zero or one ingredient."),
            width="100%",
            spacing="4",
        ),
        rx.card(
            rx.vstack(
                rx.hstack(
                    rx.input(
                        placeholder="Add pantry ingredient",
                        value=State.pantry_input,
                        on_change=State.set_pantry_input,
                        width="100%",
                    ),
                    rx.button("Add", on_click=State.add_pantry_item_action),
                    rx.button("Refresh", on_click=State.refresh_pantry, variant="outline"),
                    rx.button("Seed Demo Pantry", on_click=State.seed_demo_pantry, variant="outline"),
                    width="100%",
                ),
                rx.text(
                    "Save at least one scraped recipe first, then run recipe matching from this page.",
                    size="2",
                    color="gray",
                ),
                spacing="3",
                width="100%",
            ),
            width="100%",
        ),
        rx.card(
            rx.vstack(
                rx.heading("Available Ingredients", size="4"),
                pantry_badges,
                spacing="3",
                width="100%",
            ),
            width="100%",
        ),
        rx.button("Find Matching Recipes", on_click=State.refresh_matches, width="240px"),
        rx.card(
            rx.vstack(
                rx.heading("Recipe Matches", size="4"),
                recipe_match_list,
                spacing="3",
                width="100%",
            ),
            width="100%",
        ),
    )


def sites_page() -> rx.Component:
    site_cards = [
        rx.card(
            rx.vstack(
                rx.hstack(
                    rx.heading(domain, size="4"),
                    rx.badge("configured", color_scheme="green"),
                    justify="between",
                    width="100%",
                ),
                rx.text(f"Title selector: {pointer.title}", size="2"),
                rx.text(f"Ingredient selector: {pointer.ingredients}", size="2"),
                rx.text(
                    f"Instruction selector: {pointer.instructions or 'Not configured'}",
                    size="2",
                ),
                spacing="2",
                width="100%",
            ),
            width="100%",
        )
        for domain, pointer in SUPPORTED_SITES
    ]
    return page_shell(
        "Configured Source Sites",
        "Review the domains supported by the scraper so you know which recipe URLs are ready to test.",
        rx.hstack(
            stat_card("Configured domains", State.supported_site_count, "Entries currently loaded from `SITE_POINTERS`."),
            stat_card("Scraper mode", "Stealth", "SeleniumBase Playwright stealth mode is enabled."),
            width="100%",
            spacing="4",
        ),
        rx.vstack(*site_cards, spacing="4", width="100%"),
    )


app = rx.App()
app.add_page(scrape_page, route="/", title="RINE | Scrape")
app.add_page(nutrition_page, route="/nutrition", title="RINE | Nutrition")
app.add_page(pantry_page, route="/pantry", title="RINE | Pantry")
app.add_page(sites_page, route="/sites", title="RINE | Supported Sites")
