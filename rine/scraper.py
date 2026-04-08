"""SeleniumBase scraping helpers and per-site selector configuration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from seleniumbase import SB


@dataclass(frozen=True)
class SitePointer:
    title: str
    ingredients: str
    instructions: str | None = None


SITE_POINTERS: dict[str, SitePointer] = {
    "allrecipes.com": SitePointer(
        title="h1",
        ingredients='li[data-id="structured-ingredients_1-0"] p, span.ingredients-item-name',
        instructions='li[data-id^="mntl-sc-block_2-0"] p',
    ),
    "foodnetwork.com": SitePointer(
        title="h1.o-AssetTitle__a-Headline",
        ingredients=".o-Ingredients__a-Ingredient",
        instructions=".o-Method__m-Body li",
    ),
    "simplyrecipes.com": SitePointer(
        title="h1",
        ingredients='div.loc.article-post-body li, div.mntl-structured-ingredients__list-item',
        instructions="div.article-post-body__content li",
    ),
}


def list_supported_sites() -> list[tuple[str, SitePointer]]:
    return sorted(SITE_POINTERS.items(), key=lambda item: item[0])


def _domain_from_url(url: str) -> str:
    hostname = urlparse(url).netloc.lower().replace("www.", "")
    return hostname


def _collect_text(sb: SB, selector: str | None) -> list[str]:
    if not selector:
        return []
    elements = sb.find_elements(selector)
    return [element.text.strip() for element in elements if element.text and element.text.strip()]


def _scrape_with_session(
    session_kwargs: dict[str, Any],
    url: str,
    pointers: SitePointer,
    domain: str,
    timeout: int,
) -> dict[str, str | list[str]]:
    with SB(**session_kwargs) as sb:
        sb.open(url)
        sb.wait_for_ready_state_complete(timeout=timeout)

        try:
            sb.wait_for_element_present(pointers.title, timeout=timeout)
        except Exception as exc:
            raise RuntimeError(
                f"Title selector failed for {domain}: {pointers.title}"
            ) from exc

        try:
            title = sb.get_text(pointers.title).strip()
        except Exception as exc:
            raise RuntimeError("Recipe title could not be extracted.") from exc

        try:
            sb.wait_for_element_present(pointers.ingredients, timeout=timeout)
            ingredients = _collect_text(sb, pointers.ingredients)
        except Exception as exc:
            raise RuntimeError(
                f"Ingredient selector failed or changed for {domain}: {pointers.ingredients}"
            ) from exc

        try:
            instructions = _collect_text(sb, pointers.instructions)
        except Exception:
            instructions = []

        if not ingredients:
            raise RuntimeError(
                f"No ingredient text found for {domain}. Inspect selectors in SITE_POINTERS."
            )

        combined_text = "\n".join(ingredients + instructions)
        return {
            "title": title,
            "source_url": url,
            "ingredients_text": "\n".join(ingredients),
            "instructions_text": "\n".join(instructions),
            "combined_text": combined_text,
        }


def scrape_recipe_text(url: str, timeout: int = 25) -> dict[str, str | list[str]]:
    domain = _domain_from_url(url)
    if domain not in SITE_POINTERS:
        raise ValueError(
            f"No site pointers configured for '{domain}'. Add selectors to SITE_POINTERS."
        )

    pointers = SITE_POINTERS[domain]
    session_options = [
        {
            "browser": "chrome",
            "incognito": True,
            "headless": True,
        },
    ]

    errors: list[str] = []
    for session_kwargs in session_options:
        try:
            return _scrape_with_session(session_kwargs, url, pointers, domain, timeout)
        except Exception as exc:
            mode = "standard Chrome"
            errors.append(f"{mode}: {exc}")

    raise RuntimeError(f"Scraping failed for {url}: {' | '.join(errors)}")


if __name__ == "__main__":
    demo_url = "https://www.allrecipes.com/recipe/24074/alysias-basic-meat-lasagna/"
    payload = scrape_recipe_text(demo_url)
    print(payload["title"])
    print(payload["ingredients_text"])
