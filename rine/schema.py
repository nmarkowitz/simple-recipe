"""Pydantic schemas for recipe, ingredient, and nutrition payloads."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class NutritionSummary(BaseModel):
    calories: float = 0.0
    protein_g: float = 0.0
    carbs_g: float = 0.0
    fat_g: float = 0.0


class Ingredient(BaseModel):
    name: str = Field(..., description="Normalized ingredient name.")
    quantity: float | None = Field(
        default=None, description="Numeric quantity when one is known."
    )
    unit: str | None = Field(
        default=None, description="Normalized unit such as g, cup, tbsp, or item."
    )
    usda_id: str | None = Field(
        default=None, description="Matched USDA FoodData Central identifier."
    )


class Recipe(BaseModel):
    title: str
    source_url: HttpUrl | str
    ingredients_list: list[Ingredient] = Field(default_factory=list)
    nutrition_summary: NutritionSummary = Field(default_factory=NutritionSummary)

    def as_db_payload(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "source_url": str(self.source_url),
            "ingredients_json": [ingredient.model_dump() for ingredient in self.ingredients_list],
            "nutrition_summary": self.nutrition_summary.model_dump(),
        }
