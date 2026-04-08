"""LLM prompt construction and ingredient schema validation."""

from __future__ import annotations

import json
import os
from textwrap import dedent

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import ValidationError

from rine.schema import Ingredient


load_dotenv()


FEW_SHOT_EXAMPLES = dedent(
    """
    Example 1
    Input:
    1 cup chopped onion
    2 tbsp olive oil
    3 medium carrots

    Output:
    [
      {"name": "onion", "quantity": 1, "unit": "cup", "usda_id": null},
      {"name": "olive oil", "quantity": 2, "unit": "tbsp", "usda_id": null},
      {"name": "carrot", "quantity": 3, "unit": "item", "usda_id": null}
    ]

    Example 2
    Input:
    Kosher salt, to taste
    1 (14-ounce) can diced tomatoes

    Output:
    [
      {"name": "kosher salt", "quantity": null, "unit": null, "usda_id": null},
      {"name": "diced tomatoes", "quantity": 1, "unit": "can", "usda_id": null}
    ]
    """
).strip()


def build_ingredient_prompt(raw_text: str) -> str:
    return dedent(
        f"""
        You are a recipe extraction engine.
        Return only valid JSON.
        Do not include markdown fences, commentary, or explanations.
        Normalize units when obvious.
        If quantity is unknown, use null.
        If the ingredient is count-based like "3 medium carrots", use unit "item".
        Do not guess USDA ids.

        {FEW_SHOT_EXAMPLES}

        Extract ingredients from this text:
        {raw_text}
        """
    ).strip()


def parse_ingredients_with_llm(
    raw_text: str,
    model: str = "gpt-4.1-mini",
    api_key: str | None = None,
) -> list[Ingredient]:
    client = OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
    prompt = build_ingredient_prompt(raw_text)

    response = client.responses.create(
        model=model,
        temperature=0,
        input=prompt,
    )
    output_text = response.output_text.strip()

    try:
        payload = json.loads(output_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"LLM did not return valid JSON: {output_text}") from exc

    try:
        return [Ingredient.model_validate(item) for item in payload]
    except ValidationError as exc:
        raise ValueError("LLM output did not match the Ingredient schema.") from exc
