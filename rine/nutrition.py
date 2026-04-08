"""USDA FoodData Central lookups and nutrition normalization placeholders."""

from __future__ import annotations

import os
from typing import Any

import requests
from dotenv import load_dotenv


load_dotenv()

USDA_SEARCH_URL = "https://api.nal.usda.gov/fdc/v1/foods/search"
MACRO_IDS = {
    "calories": 1008,
    "protein_g": 1003,
    "fat_g": 1004,
    "carbs_g": 1005,
}


def _extract_macros(food: dict[str, Any]) -> dict[str, float | str | None]:
    nutrients = {item.get("nutrientId"): item.get("value") for item in food.get("foodNutrients", [])}
    return {
        "usda_id": str(food.get("fdcId")) if food.get("fdcId") else None,
        "description": food.get("description"),
        "calories": float(nutrients.get(MACRO_IDS["calories"], 0.0) or 0.0),
        "protein_g": float(nutrients.get(MACRO_IDS["protein_g"], 0.0) or 0.0),
        "fat_g": float(nutrients.get(MACRO_IDS["fat_g"], 0.0) or 0.0),
        "carbs_g": float(nutrients.get(MACRO_IDS["carbs_g"], 0.0) or 0.0),
    }


def get_closest_match(
    ingredient_name: str,
    api_key: str | None = None,
    page_size: int = 1,
) -> dict[str, float | str | None]:
    key = api_key or os.getenv("USDA_API_KEY")
    if not key:
        raise ValueError("USDA_API_KEY is not set.")

    params = {
        "api_key": key,
        "query": ingredient_name,
        "pageSize": page_size,
        "dataType": ["Foundation", "SR Legacy", "Survey (FNDDS)"],
    }
    response = requests.get(USDA_SEARCH_URL, params=params, timeout=20)
    response.raise_for_status()
    foods = response.json().get("foods", [])

    if not foods:
        raise LookupError(f"No USDA match found for '{ingredient_name}'.")

    best_match = foods[0]
    return _extract_macros(best_match)


def normalize_to_grams(quantity: float | None, unit: str | None, ingredient_name: str) -> float | None:
    # Placeholder for unit normalization before USDA nutrient scaling.
    # Example future mapping:
    # - "3 medium carrots" -> estimate average grams per medium carrot
    # - volume units -> convert via ingredient density tables
    _ = (quantity, unit, ingredient_name)
    return None
