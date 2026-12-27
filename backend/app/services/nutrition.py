from __future__ import annotations

"""
Honest nutritional intelligence layer for Twiggy Genie.

Dataset ground truth: `dishes.json` contains ONLY
  id, restaurant_id, name, veg_type, jain_friendly, spice_level,
  allergens, price, prep_minutes, rating.

There are NO structured `protein_g`, `sugar_g`, `calories`, or `ingredients`
fields anywhere in the dataset. This module therefore:
  1. Never fabricates numeric protein/sugar values.
  2. Never labels a dish VERIFIED zero-sugar, low-sugar, or high-protein.
  3. Uses transparent dish-name / cuisine ingredient heuristics to:
     - EXCLUDE obvious sweet/dessert items and sweet-chutney/refined-carb street food
       when a user asks for zero-sugar or low-sugar meals.
     - PRIORITIZE genuinely protein-rich savoury dishes (paneer, chicken, fish,
       prawn, crab, egg, sprouts, quinoa, dal) when a user asks for high-protein food.
     - Clearly label every nutritional evaluation as an ingredient-based estimate
       with exact verification status UNKNOWN (or FAILED for obvious sweet desserts).
"""

import re
from dataclasses import dataclass
from typing import Literal

ProteinTier = Literal["high_indicator", "moderate_indicator", "low_indicator", "unknown"]
SugarTier = Literal[
    "savory_no_sugar_added_indicator",
    "uncertain_sauce",
    "sweet_chutney_or_sauce_risk",
    "high_sugar_likely",
    "unknown",
]

NUTRITION_METADATA_AVAILABLE = False
MISSING_NUTRITION_FIELDS = ["protein_g", "sugar_g", "calories", "ingredients"]


@dataclass(frozen=True)
class DishNutritionHeuristic:
    protein_tier: ProteinTier
    sugar_tier: SugarTier
    key_ingredients_hint: str
    protein_score: int  # relative heuristic ranking signal ONLY (never grams)
    sugar_score: int    # relative heuristic ranking signal for low/zero sugar
    caveat: str | None = None


# Covers all 46 unique base dishes present in data/raw/twiggy_genie_v1/dishes.json
BASE_DISH_HEURISTICS: dict[str, DishNutritionHeuristic] = {
    # --- High-protein, savoury, cleaner whole-food indicators ---
    "grilled chicken bowl": DishNutritionHeuristic(
        "high_indicator", "savory_no_sugar_added_indicator", "grilled chicken",
        protein_score=100, sugar_score=95,
    ),
    "paneer tikka salad": DishNutritionHeuristic(
        "high_indicator", "savory_no_sugar_added_indicator", "paneer, fresh salad",
        protein_score=96, sugar_score=92,
    ),
    "sprouts chaat": DishNutritionHeuristic(
        "high_indicator", "savory_no_sugar_added_indicator", "sprouted legumes",
        protein_score=86, sugar_score=78,
        caveat="Check whether sweet tamarind chutney is added by the kitchen.",
    ),
    "quinoa salad": DishNutritionHeuristic(
        "moderate_indicator", "savory_no_sugar_added_indicator", "quinoa, vegetables",
        protein_score=76, sugar_score=90,
        caveat="Confirm dressing has no added sugar.",
    ),
    "fish fry": DishNutritionHeuristic(
        "high_indicator", "savory_no_sugar_added_indicator", "fish",
        protein_score=94, sugar_score=90,
    ),
    "crab masala": DishNutritionHeuristic(
        "high_indicator", "savory_no_sugar_added_indicator", "crab",
        protein_score=92, sugar_score=85,
    ),
    "prawn curry": DishNutritionHeuristic(
        "high_indicator", "savory_no_sugar_added_indicator", "prawns",
        protein_score=92, sugar_score=85,
    ),
    "chettinad chicken": DishNutritionHeuristic(
        "high_indicator", "savory_no_sugar_added_indicator", "chicken, spices",
        protein_score=92, sugar_score=86,
    ),
    "rogan josh": DishNutritionHeuristic(
        "high_indicator", "savory_no_sugar_added_indicator", "mutton, spiced gravy",
        protein_score=88, sugar_score=84,
    ),
    "kadai paneer": DishNutritionHeuristic(
        "high_indicator", "savory_no_sugar_added_indicator", "paneer, bell peppers, tomato gravy",
        protein_score=90, sugar_score=82,
        caveat="Gravy preparation may vary; confirm no sugar added.",
    ),
    "paneer butter masala": DishNutritionHeuristic(
        "high_indicator", "uncertain_sauce", "paneer, creamy tomato gravy",
        protein_score=84, sugar_score=58,
        caveat="Restaurant tomato-butter gravies sometimes contain added sugar or honey.",
    ),
    "butter chicken": DishNutritionHeuristic(
        "high_indicator", "uncertain_sauce", "chicken, creamy tomato gravy",
        protein_score=86, sugar_score=55,
        caveat="Makhani gravy frequently contains added sugar; confirm with the restaurant.",
    ),
    "chilli paneer": DishNutritionHeuristic(
        "high_indicator", "uncertain_sauce", "paneer, Indo-Chinese sauce",
        protein_score=80, sugar_score=42,
        caveat="Indo-Chinese sauces often contain added sugar.",
    ),
    "kung pao chicken": DishNutritionHeuristic(
        "high_indicator", "uncertain_sauce", "chicken, stir-fry sauce",
        protein_score=84, sugar_score=42,
        caveat="Stir-fry sauces frequently contain added sugar.",
    ),
    "chicken kathi roll": DishNutritionHeuristic(
        "high_indicator", "savory_no_sugar_added_indicator", "chicken, paratha wrap",
        protein_score=78, sugar_score=70,
    ),
    "hyderabadi chicken biryani": DishNutritionHeuristic(
        "high_indicator", "savory_no_sugar_added_indicator", "chicken, basmati rice",
        protein_score=80, sugar_score=72,
    ),
    "mutton biryani": DishNutritionHeuristic(
        "high_indicator", "savory_no_sugar_added_indicator", "mutton, basmati rice",
        protein_score=80, sugar_score=72,
    ),
    "egg biryani": DishNutritionHeuristic(
        "high_indicator", "savory_no_sugar_added_indicator", "egg, basmati rice",
        protein_score=76, sugar_score=74,
    ),
    "paneer biryani": DishNutritionHeuristic(
        "high_indicator", "savory_no_sugar_added_indicator", "paneer, basmati rice",
        protein_score=78, sugar_score=72,
    ),
    "egg fried rice": DishNutritionHeuristic(
        "moderate_indicator", "uncertain_sauce", "egg, rice, soy sauce",
        protein_score=64, sugar_score=52,
        caveat="Soy/stir-fry sauces may contain small amounts of sugar.",
    ),

    # --- Moderate protein savoury dishes ---
    "dal makhani": DishNutritionHeuristic(
        "moderate_indicator", "savory_no_sugar_added_indicator", "black lentils, kidney beans",
        protein_score=72, sugar_score=78,
        caveat="Lentils offer moderate plant protein; confirm gravy has no added sugar.",
    ),
    "chole bhature": DishNutritionHeuristic(
        "moderate_indicator", "savory_no_sugar_added_indicator", "chickpeas, fried bread",
        protein_score=62, sugar_score=60,
        caveat="Chickpeas add protein, though bhature is refined flour and deep-fried.",
    ),
    "millet khichdi": DishNutritionHeuristic(
        "moderate_indicator", "savory_no_sugar_added_indicator", "millet, lentils",
        protein_score=64, sugar_score=88,
    ),
    "idli sambar": DishNutritionHeuristic(
        "moderate_indicator", "savory_no_sugar_added_indicator", "steamed rice cake, lentil sambar",
        protein_score=52, sugar_score=72,
    ),
    "veg thali (coastal)": DishNutritionHeuristic(
        "moderate_indicator", "savory_no_sugar_added_indicator", "mixed veg meal, lentils",
        protein_score=56, sugar_score=68,
    ),

    # --- Lower-protein savoury staples ---
    "medu vada": DishNutritionHeuristic(
        "low_indicator", "savory_no_sugar_added_indicator", "urad dal fritter",
        protein_score=38, sugar_score=70,
    ),
    "masala dosa": DishNutritionHeuristic(
        "low_indicator", "savory_no_sugar_added_indicator", "rice-lentil crepe, potato",
        protein_score=30, sugar_score=66,
    ),
    "mysore masala dosa": DishNutritionHeuristic(
        "low_indicator", "savory_no_sugar_added_indicator", "rice-lentil crepe, spiced chutney",
        protein_score=30, sugar_score=64,
    ),
    "rava upma": DishNutritionHeuristic(
        "low_indicator", "savory_no_sugar_added_indicator", "semolina",
        protein_score=24, sugar_score=72,
    ),
    "aloo paratha": DishNutritionHeuristic(
        "low_indicator", "savory_no_sugar_added_indicator", "whole wheat flatbread, potato",
        protein_score=26, sugar_score=68,
    ),
    "jeera rice": DishNutritionHeuristic(
        "low_indicator", "savory_no_sugar_added_indicator", "cumin rice",
        protein_score=14, sugar_score=66,
    ),
    "lemon rice": DishNutritionHeuristic(
        "low_indicator", "savory_no_sugar_added_indicator", "tempered rice",
        protein_score=16, sugar_score=66,
    ),
    "veg dum biryani": DishNutritionHeuristic(
        "low_indicator", "savory_no_sugar_added_indicator", "spiced rice, vegetables",
        protein_score=26, sugar_score=64,
    ),
    "veg hakka noodles": DishNutritionHeuristic(
        "low_indicator", "uncertain_sauce", "noodles, stir-fry sauces",
        protein_score=18, sugar_score=44,
        caveat="Refined noodles with sauces that may contain added sugar.",
    ),
    "schezwan fried rice": DishNutritionHeuristic(
        "low_indicator", "uncertain_sauce", "rice, schezwan sauce",
        protein_score=16, sugar_score=40,
        caveat="Commercial schezwan sauces commonly contain added sugar.",
    ),
    "veg manchurian": DishNutritionHeuristic(
        "low_indicator", "sweet_chutney_or_sauce_risk", "fried veg balls, sweet-tangy sauce",
        protein_score=18, sugar_score=20,
        caveat="Manchurian glaze commonly contains added sugar.",
    ),

    # --- Street food with sweet chutney / high refined carb risk ---
    "pav bhaji": DishNutritionHeuristic(
        "low_indicator", "sweet_chutney_or_sauce_risk", "buttered potato mash, white bread roll",
        protein_score=16, sugar_score=22,
        caveat="Carb-heavy dish; white pav and chutneys often contain sugar.",
    ),
    "vada pav": DishNutritionHeuristic(
        "low_indicator", "sweet_chutney_or_sauce_risk", "potato fritter, white bread roll",
        protein_score=14, sugar_score=20,
        caveat="Refined carbs; sweet chutney is commonly added.",
    ),
    "dabeli": DishNutritionHeuristic(
        "low_indicator", "sweet_chutney_or_sauce_risk", "spiced potato, sweet tamarind chutney, pav",
        protein_score=12, sugar_score=10,
        caveat="Typically prepared with sweet date-tamarind chutney and sugar-spiced masala.",
    ),
    "pani puri": DishNutritionHeuristic(
        "low_indicator", "sweet_chutney_or_sauce_risk", "fried shells, potato, sweet/tangy water",
        protein_score=8, sugar_score=12,
        caveat="Low protein; often served with sweet tamarind chutney.",
    ),
    "bhel puri": DishNutritionHeuristic(
        "low_indicator", "sweet_chutney_or_sauce_risk", "puffed rice, sweet chutney, sev",
        protein_score=10, sugar_score=10,
        caveat="Puffed rice street snack typically tossed with sweet chutney.",
    ),

    # --- Desserts (clearly high sugar) ---
    "chocolate brownie": DishNutritionHeuristic(
        "low_indicator", "high_sugar_likely", "chocolate, sugar, flour",
        protein_score=10, sugar_score=0,
        caveat="Dessert item — expected to contain significant sugar.",
    ),
    "rasmalai": DishNutritionHeuristic(
        "low_indicator", "high_sugar_likely", "milk solids, sugar syrup",
        protein_score=22, sugar_score=0,
        caveat="Dessert soaked in sweetened milk/syrup.",
    ),
    "gulab jamun": DishNutritionHeuristic(
        "low_indicator", "high_sugar_likely", "fried milk solids, sugar syrup",
        protein_score=12, sugar_score=0,
        caveat="Dessert soaked in sugar syrup.",
    ),
    "fruit custard": DishNutritionHeuristic(
        "low_indicator", "high_sugar_likely", "sweetened milk custard, fruit",
        protein_score=14, sugar_score=0,
        caveat="Dessert item with sweetened milk and fruit sugars.",
    ),
    "peanut chikki": DishNutritionHeuristic(
        "low_indicator", "high_sugar_likely", "peanuts, jaggery/sugar",
        protein_score=34, sugar_score=0,
        caveat="Confectionery bound with jaggery or sugar syrup.",
    ),
}

# Normalize goal aliases
NUTRITION_GOAL_ALIASES: dict[str, str] = {
    "zero_sugar": "zero_sugar",
    "zero sugar": "zero_sugar",
    "zero-sugar": "zero_sugar",
    "no sugar": "zero_sugar",
    "sugar free": "zero_sugar",
    "sugar-free": "zero_sugar",
    "sugarfree": "zero_sugar",
    "no added sugar": "zero_sugar",
    "without sugar": "zero_sugar",
    "low_sugar": "low_sugar",
    "low sugar": "low_sugar",
    "low-sugar": "low_sugar",
    "less sugar": "low_sugar",
    "diabetic": "low_sugar",
    "high_protein": "high_protein",
    "high protein": "high_protein",
    "high-protein": "high_protein",
    "protein rich": "high_protein",
    "protein-rich": "high_protein",
    "more protein": "high_protein",
    "extra protein": "high_protein",
    "protein": "high_protein",
    "protien": "high_protein",
    "low_carb": "low_carb",
    "low carb": "low_carb",
    "keto": "low_carb",
}


def normalize_nutrition_goals(goals: list[str] | None) -> list[str]:
    if not goals:
        return []
    out: list[str] = []
    for g in goals:
        key = re.sub(r"\s+", " ", str(g).strip().lower())
        norm = NUTRITION_GOAL_ALIASES.get(key)
        if norm and norm not in out:
            out.append(norm)
    # zero_sugar is stricter than low_sugar; keep zero_sugar if both present
    if "zero_sugar" in out and "low_sugar" in out:
        out.remove("low_sugar")
    return out


def base_dish_name(dish_name: str) -> str:
    return re.sub(r"\s*\((Combo|Large|Regular|Special)\)$", "", (dish_name or "").strip(), flags=re.I).strip().lower()


def estimate_dish_nutrition(dish_name: str, cuisine: str = "") -> dict:
    base = base_dish_name(dish_name)
    h = BASE_DISH_HEURISTICS.get(base)

    if not h:
        # Safe cuisine-level fallback without guessing protein/sugar grams
        c_low = (cuisine or "").lower()
        if "dessert" in c_low:
            h = DishNutritionHeuristic(
                "low_indicator", "high_sugar_likely", "dessert dish",
                protein_score=10, sugar_score=0,
                caveat="Dessert category — likely contains added sugar.",
            )
        elif "seafood" in c_low:
            h = DishNutritionHeuristic(
                "high_indicator", "savory_no_sugar_added_indicator", "seafood",
                protein_score=82, sugar_score=78,
            )
        else:
            h = DishNutritionHeuristic(
                "unknown", "unknown", "unclassified dish",
                protein_score=20, sugar_score=40,
                caveat="Insufficient menu metadata to estimate nutrition.",
            )

    return {
        "has_verified_nutrition": False,
        "missing_fields": MISSING_NUTRITION_FIELDS,
        "protein_tier": h.protein_tier,
        "sugar_tier": h.sugar_tier,
        "protein_score": h.protein_score,
        "sugar_score": h.sugar_score,
        "key_ingredients_hint": h.key_ingredients_hint,
        "caveat": h.caveat,
        "protein_note": (
            f"Estimated from dish name ({h.key_ingredients_hint}); exact protein grams not in menu data."
            if h.protein_tier in ("high_indicator", "moderate_indicator")
            else f"Likely lower protein ({h.key_ingredients_hint}); exact grams not in menu data."
        ),
        "sugar_note": (
            "Likely high in sugar (dessert/sweetened item)."
            if h.sugar_tier == "high_sugar_likely"
            else "May contain sweet chutney or sugary sauce."
            if h.sugar_tier == "sweet_chutney_or_sauce_risk"
            else "Sauces/gravies may contain added sugar — confirm with restaurant."
            if h.sugar_tier == "uncertain_sauce"
            else "Savoury dish name; exact sugar grams and hidden added sugar are not verified in menu data."
        ),
    }


def evaluate_nutrition_goal(goal: str, nutrition: dict) -> tuple[str, str, int]:
    """
    Return (constraint_status, reason, relevance_points).
    CRITICAL: Never returns VERIFIED for exact nutrition because dataset lacks macros!
      - FAILED: clearly conflicts (e.g. dessert for zero_sugar, or low-protein snack for high_protein).
      - UNKNOWN: dish looks compatible by ingredient heuristic, but exact macro values are missing.
    """
    p_tier = nutrition["protein_tier"]
    s_tier = nutrition["sugar_tier"]

    if goal == "zero_sugar":
        if s_tier == "high_sugar_likely":
            return "FAILED", f"Likely high in sugar ({nutrition['key_ingredients_hint']}).", -100
        if s_tier == "sweet_chutney_or_sauce_risk":
            return "FAILED", f"Street/glazed dish with sweet chutney or sugar sauce risk ({nutrition['key_ingredients_hint']}).", -60
        if s_tier == "uncertain_sauce":
            return (
                "UNKNOWN",
                f"Exact sugar content unavailable; {nutrition['sugar_note']}",
                10,
            )
        if s_tier == "savory_no_sugar_added_indicator":
            return (
                "UNKNOWN",
                "Savoury dish — cannot verify 0g sugar because sugar metadata is missing from the menu dataset.",
                32,
            )
        return "UNKNOWN", "Sugar content metadata is missing from the menu dataset.", 0

    if goal == "low_sugar":
        if s_tier == "high_sugar_likely":
            return "FAILED", f"Dessert/sweetened item — not suitable for low-sugar preference.", -100
        if s_tier == "sweet_chutney_or_sauce_risk":
            return "FAILED", f"Often contains sweet chutney or sugary sauce ({nutrition['key_ingredients_hint']}).", -45
        if s_tier == "uncertain_sauce":
            return "UNKNOWN", f"Exact sugar unavailable; {nutrition['sugar_note']}", 16
        return (
            "UNKNOWN",
            "Savoury estimate only — exact sugar grams are not provided in the menu dataset.",
            30,
        )

    if goal == "high_protein":
        if p_tier == "high_indicator":
            return (
                "UNKNOWN",
                f"Protein-rich ingredient hint ({nutrition['key_ingredients_hint']}); exact protein grams are not verified in menu metadata.",
                nutrition["protein_score"] * 0.55,
            )
        if p_tier == "moderate_indicator":
            return (
                "UNKNOWN",
                f"Moderate protein ingredient hint ({nutrition['key_ingredients_hint']}); exact protein grams are not verified in menu metadata.",
                nutrition["protein_score"] * 0.35,
            )
        return (
            "FAILED",
            f"Not considered a high-protein option based on dish ingredients ({nutrition['key_ingredients_hint']}).",
            -80,
        )

    if goal == "low_carb":
        low_carb_bases = {"grilled chicken bowl", "paneer tikka salad", "fish fry", "crab masala", "prawn curry", "chettinad chicken", "rogan josh", "kadai paneer", "sprouts chaat"}
        hint = nutrition["key_ingredients_hint"]
        if any(k in hint for k in ("rice", "bread", "pav", "noodles", "potato", "semolina", "sugar", "flour")):
            return "FAILED", f"Likely carb-heavy ({hint}).", -60
        return "UNKNOWN", f"Exact carb grams unavailable; ingredient hint: {hint}.", 28 if nutrition["protein_tier"] == "high_indicator" else 10

    return "UNKNOWN", "Nutritional metadata is not available in the menu dataset.", 0
