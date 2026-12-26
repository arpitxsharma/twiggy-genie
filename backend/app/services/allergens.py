from __future__ import annotations

import re

ALLERGEN_ALIASES: dict[str, str] = {
    "peanut": "peanut",
    "peanuts": "peanut",
    "groundnut": "peanut",
    "groundnuts": "peanut",
    "dairy": "dairy",
    "milk": "dairy",
    "lactose": "dairy",
    "cheese": "dairy",
    "butter": "dairy",
    "ghee": "dairy",
    "paneer": "dairy",
    "gluten": "gluten",
    "wheat": "gluten",
    "soy": "soy",
    "soya": "soy",
    "soybean": "soy",
    "shellfish": "shellfish",
    "prawn": "shellfish",
    "prawns": "shellfish",
    "shrimp": "shellfish",
    "crab": "shellfish",
    "lobster": "shellfish",
    "egg": "egg",
    "eggs": "egg",
    "tree_nut": "tree_nut",
    "tree_nuts": "tree_nut",
    "tree nut": "tree_nut",
    "tree nuts": "tree_nut",
    "treenut": "tree_nut",
    "nut": "tree_nut",
    "nuts": "tree_nut",
    "cashew": "tree_nut",
    "almond": "tree_nut",
    "walnut": "tree_nut",
    "pistachio": "tree_nut",
}

DIET_ALIASES: dict[str, str] = {
    "veg": "veg",
    "vegetarian": "veg",
    "pure veg": "veg",
    "plant": "veg",
    "jain": "jain",
    "eggetarian": "eggetarian",
    "egg": "eggetarian",
    "nonveg": "nonveg",
    "non-veg": "nonveg",
    "non veg": "nonveg",
    "non_veg": "nonveg",
    "any": "nonveg",
}

VALID_DIETS = {"veg", "jain", "eggetarian", "nonveg"}


def normalize_allergen(value: str) -> str:
    cleaned = re.sub(r"\s+", " ", value.strip().lower()).replace("-", "_")
    if cleaned in ALLERGEN_ALIASES:
        return ALLERGEN_ALIASES[cleaned]
    cleaned_space = cleaned.replace("_", " ")
    if cleaned_space in ALLERGEN_ALIASES:
        return ALLERGEN_ALIASES[cleaned_space]
    return cleaned


def normalize_allergen_list(values: list[str] | None) -> list[str]:
    if not values:
        return []
    seen: list[str] = []
    for item in values:
        if not item or not str(item).strip():
            continue
        norm = normalize_allergen(str(item))
        if norm and norm not in seen:
            seen.append(norm)
    return seen


def normalize_diet(value: str | None) -> str:
    if not value:
        return "veg"
    cleaned = value.strip().lower()
    return DIET_ALIASES.get(cleaned, "veg")


def check_diet_compatibility(user_diet: str, dish_veg_type: str, jain_friendly: bool) -> tuple[bool, str]:
    diet = normalize_diet(user_diet)
    vt = (dish_veg_type or "").strip().lower()

    if diet == "jain":
        if vt == "veg" and jain_friendly:
            return True, "Dish is vegetarian and marked jain_friendly=true in menu metadata."
        return False, f"Incompatible with Jain diet (veg_type={vt}, jain_friendly={jain_friendly})."

    if diet == "veg":
        if vt == "veg":
            return True, "Dish is marked veg_type='veg' in menu metadata."
        return False, f"Incompatible with Vegetarian diet (veg_type='{vt}')."

    if diet == "eggetarian":
        if vt in ("veg", "egg"):
            return True, f"Compatible with Eggetarian diet (veg_type='{vt}')."
        return False, f"Incompatible with Eggetarian diet (veg_type='{vt}')."

    return True, f"Allowed under Non-Vegetarian diet (veg_type='{vt}')."


def check_allergen_compatibility(
    user_allergens: list[str],
    dish_allergens: list[str] | None,
) -> list[dict]:
    """
    Evaluate each prohibited allergen against dish allergen metadata.
    Policy:
      - If allergen is in dish_allergens -> FAILED (known hazard; hard-block).
      - If dish_allergens is None or empty [] -> UNKNOWN (no tags declared; never claim verified safe).
      - If dish_allergens is populated and allergen is absent -> VERIFIED (absent from declared tags).
    """
    required = normalize_allergen_list(user_allergens)
    declared = normalize_allergen_list(dish_allergens or [])
    declared_set = set(declared)
    results = []

    for allergen in required:
        if allergen in declared_set:
            results.append(
                {
                    "allergen": allergen,
                    "status": "FAILED",
                    "reason": f"Dish declares allergen '{allergen}' in menu metadata.",
                }
            )
        elif not declared:
            results.append(
                {
                    "allergen": allergen,
                    "status": "UNKNOWN",
                    "reason": (
                        f"Dish has no allergen tags declared (empty metadata). "
                        f"Absence of '{allergen}' cannot be independently verified."
                    ),
                }
            )
        else:
            results.append(
                {
                    "allergen": allergen,
                    "status": "VERIFIED",
                    "reason": (
                        f"'{allergen}' is not listed among declared allergens ({', '.join(declared)})."
                    ),
                }
            )
    return results


def merge_allergens(*lists: list[str] | None) -> list[str]:
    merged: list[str] = []
    for lst in lists:
        for item in normalize_allergen_list(lst):
            if item not in merged:
                merged.append(item)
    return merged


def strictest_diet(profile_diet: str, requested_diet: str | None) -> str:
    """Never silently relax the user's profile dietary restriction."""
    rank = {"nonveg": 0, "eggetarian": 1, "veg": 2, "jain": 3}
    p = normalize_diet(profile_diet)
    if not requested_diet:
        return p
    r = normalize_diet(requested_diet)
    return r if rank.get(r, 2) >= rank.get(p, 2) else p
