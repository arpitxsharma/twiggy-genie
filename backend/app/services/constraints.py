from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.models import Dish, Restaurant
from app.schemas import ConstraintCheck, DishRecommendation
from app.services.allergens import (
    check_allergen_compatibility,
    check_diet_compatibility,
    merge_allergens,
    strictest_diet,
)
from app.services.dish_ontology import (
    get_dish_profile,
    matches_attribute_filters,
)
from app.services.eta import calculate_eta
from app.services.nutrition import (
    estimate_dish_nutrition,
    evaluate_nutrition_goal,
    normalize_nutrition_goals,
)


@dataclass
class SearchConstraints:
    user_diet: str = "veg"
    user_allergens: list[str] = field(default_factory=list)
    city: str | None = None
    user_lat: float | None = None
    user_lng: float | None = None
    query: str | None = None
    cuisine: str | None = None
    min_price: int | None = None
    max_price: int | None = None
    max_eta_minutes: int | None = None
    min_rating: float | None = None
    min_spice: int | None = None
    max_spice: int | None = None
    preferred_spice: int | None = None
    preferred_cuisines: list[str] = field(default_factory=list)
    restaurant_id: str | None = None
    include_closed: bool = False
    only_verified_allergens: bool = False
    nutrition_goals: list[str] = field(default_factory=list)
    exclude_dish_ids: list[str] = field(default_factory=list)
    prefer_cheaper: bool = False
    preferred_temps: list[str] = field(default_factory=list)
    required_tags: list[str] = field(default_factory=list)
    avoid_tags: list[str] = field(default_factory=list)
    sort_by: str = "relevance"


# Configurable transparent deterministic ranking weights
RANK_WEIGHTS = {
    "dish_rating": 28.0,
    "restaurant_rating": 18.0,
    "price_value": 20.0,
    "eta_speed": 18.0,
    "spice_match": 10.0,
    "cuisine_match": 6.0,
}


def evaluate_dish(
    dish: Dish,
    restaurant: Restaurant,
    c: SearchConstraints,
) -> DishRecommendation:
    checks: list[ConstraintCheck] = []
    eligible = True
    has_unknown_safety = False

    effective_diet = strictest_diet(c.user_diet, None)
    all_allergens = merge_allergens(c.user_allergens)

    # 1. Restaurant open status (hard)
    if restaurant.is_open:
        checks.append(
            ConstraintCheck(
                name="Restaurant Open",
                kind="hard",
                status="VERIFIED",
                reason=f"{restaurant.name} is open (hours: {restaurant.open_hours}).",
                evidence_source="restaurant.is_open",
            )
        )
    else:
        eligible = False
        checks.append(
            ConstraintCheck(
                name="Restaurant Open",
                kind="hard",
                status="FAILED",
                reason=f"{restaurant.name} is currently closed and cannot accept orders.",
                evidence_source="restaurant.is_open",
            )
        )

    # 2. Dietary restriction (hard)
    diet_ok, diet_reason = check_diet_compatibility(effective_diet, dish.veg_type, dish.jain_friendly)
    if not diet_ok:
        eligible = False
    checks.append(
        ConstraintCheck(
            name=f"Diet ({effective_diet})",
            kind="hard",
            status="VERIFIED" if diet_ok else "FAILED",
            reason=diet_reason,
            evidence_source="dish.veg_type & dish.jain_friendly",
        )
    )

    # 3. Allergen checks (hard; empty metadata is UNKNOWN)
    allergen_data_status = "DECLARED" if (dish.allergens and len(dish.allergens) > 0) else "UNKNOWN_EMPTY"
    a_results = check_allergen_compatibility(all_allergens, dish.allergens)
    for res in a_results:
        st = res["status"]
        if st == "FAILED":
            eligible = False
        elif st == "UNKNOWN":
            has_unknown_safety = True
            if c.only_verified_allergens:
                eligible = False
        checks.append(
            ConstraintCheck(
                name=f"No {res['allergen']}",
                kind="hard",
                status=st,
                reason=res["reason"],
                evidence_source="dish.allergens",
            )
        )

    # 4. Delivery ETA (flexible/explicit)
    eta_city = c.city or restaurant.city
    eta_min, dist_km, eta_source = calculate_eta(
        dish.prep_minutes,
        restaurant.lat,
        restaurant.lng,
        eta_city,
        c.user_lat,
        c.user_lng,
    )
    if c.max_eta_minutes is not None:
        eta_ok = eta_min <= c.max_eta_minutes
        if not eta_ok:
            eligible = False
        checks.append(
            ConstraintCheck(
                name=f"ETA ≤ {c.max_eta_minutes}m",
                kind="soft",
                status="VERIFIED" if eta_ok else "FAILED",
                reason=f"Estimated {eta_min}m ({dish.prep_minutes}m prep + {dist_km} km travel, {eta_source}).",
                evidence_source="dish.prep_minutes & restaurant.lat/lng",
            )
        )
    else:
        checks.append(
            ConstraintCheck(
                name="Delivery ETA",
                kind="soft",
                status="MATCHED",
                reason=f"Estimated {eta_min}m ({dish.prep_minutes}m prep + {dist_km} km travel, {eta_source}).",
                evidence_source="dish.prep_minutes & restaurant.lat/lng",
            )
        )

    # 5. Price constraint (supports min_price, max_price, and ranges like ₹500–₹1000)
    if c.min_price is not None and c.max_price is not None:
        price_ok = c.min_price <= dish.price <= c.max_price
        if not price_ok:
            eligible = False
        checks.append(
            ConstraintCheck(
                name=f"Price ₹{c.min_price}–₹{c.max_price}",
                kind="soft",
                status="VERIFIED" if price_ok else "FAILED",
                reason=f"Menu price is ₹{dish.price}.",
                evidence_source="dish.price",
            )
        )
    elif c.min_price is not None:
        price_ok = dish.price >= c.min_price
        if not price_ok:
            eligible = False
        checks.append(
            ConstraintCheck(
                name=f"Price ≥ ₹{c.min_price}",
                kind="soft",
                status="VERIFIED" if price_ok else "FAILED",
                reason=f"Menu price is ₹{dish.price}.",
                evidence_source="dish.price",
            )
        )
    elif c.max_price is not None:
        price_ok = dish.price <= c.max_price
        if not price_ok:
            eligible = False
        checks.append(
            ConstraintCheck(
                name=f"Price ≤ ₹{c.max_price}",
                kind="soft",
                status="VERIFIED" if price_ok else "FAILED",
                reason=f"Menu price is ₹{dish.price}.",
                evidence_source="dish.price",
            )
        )

    # 6. Spice preference / filter
    if c.min_spice is not None:
        sp_ok = dish.spice_level >= c.min_spice
        if not sp_ok:
            eligible = False
        checks.append(
            ConstraintCheck(
                name=f"Spice ≥ {c.min_spice}",
                kind="soft",
                status="MATCHED" if sp_ok else "FAILED",
                reason=f"Dish spice level is {dish.spice_level}/5.",
                evidence_source="dish.spice_level",
            )
        )
    elif c.max_spice is not None:
        sp_ok = dish.spice_level <= c.max_spice
        if not sp_ok:
            eligible = False
        checks.append(
            ConstraintCheck(
                name=f"Spice ≤ {c.max_spice}",
                kind="soft",
                status="MATCHED" if sp_ok else "FAILED",
                reason=f"Dish spice level is {dish.spice_level}/5.",
                evidence_source="dish.spice_level",
            )
        )

    # 7. Minimum rating
    if c.min_rating is not None:
        r_ok = dish.rating >= c.min_rating or restaurant.rating >= c.min_rating
        if not r_ok:
            eligible = False
        checks.append(
            ConstraintCheck(
                name=f"Rating ≥ {c.min_rating}",
                kind="soft",
                status="VERIFIED" if r_ok else "FAILED",
                reason=f"Dish rating {dish.rating}, restaurant rating {restaurant.rating}.",
                evidence_source="dish.rating & restaurant.rating",
            )
        )

    # 7b. Nutritional goals (dish-name heuristics only — NEVER labeled VERIFIED!)
    nutrition = estimate_dish_nutrition(dish.name, restaurant.cuisine)
    norm_goals = normalize_nutrition_goals(c.nutrition_goals)
    nutrition_points = 0.0
    nutrition_match_tier = "none"
    nutrition_failed = False

    if norm_goals:
        nutrition_match_tier = "ingredient_estimate"
        has_unknown_safety = True
        goal_labels = {
            "zero_sugar": "Zero sugar",
            "low_sugar": "Low sugar",
            "high_protein": "High protein",
            "low_carb": "Low carb",
        }
        for g in norm_goals:
            st, reason, pts = evaluate_nutrition_goal(g, nutrition)
            nutrition_points += pts
            if st == "FAILED":
                eligible = False
                nutrition_failed = True
                nutrition_match_tier = "mismatch"
            checks.append(
                ConstraintCheck(
                    name=goal_labels.get(g, g),
                    kind="soft",
                    status=st,  # strictly UNKNOWN or FAILED — never VERIFIED without macro metadata
                    reason=reason,
                    evidence_source="dish.name heuristic (no protein_g/sugar_g metadata)",
                )
            )

    # 7b-2. Semantic temperature / texture / meal / negative style filters (from complete 47-dish ontology)
    dish_profile = get_dish_profile(dish.name, restaurant.cuisine)
    attr_bonus = 0.0
    attr_reasons: list[str] = []
    if c.preferred_temps or c.required_tags or c.avoid_tags:
        attr_ok, attr_bonus, attr_reasons = matches_attribute_filters(
            dish_profile,
            preferred_temps=c.preferred_temps or None,
            required_tags=c.required_tags or None,
            avoid_tags=c.avoid_tags or None,
        )
        if not attr_ok:
            eligible = False
            checks.append(
                ConstraintCheck(
                    name="Matches request",
                    kind="soft",
                    status="FAILED",
                    reason=f"{dish.name} does not match requested style ({', '.join(attr_reasons)}).",
                    evidence_source="dish_ontology",
                )
            )
        else:
            checks.append(
                ConstraintCheck(
                    name="Matches request",
                    kind="soft",
                    status="MATCHED",
                    reason=f"{dish_profile.short_desc}.",
                    evidence_source="dish_ontology",
                )
            )

    # 7c. Excluded dishes (from user feedback / rejection)
    excluded_set = {x.upper() for x in (c.exclude_dish_ids or [])}
    if dish.id.upper() in excluded_set:
        eligible = False
        checks.append(
            ConstraintCheck(
                name="Not previously rejected",
                kind="soft",
                status="FAILED",
                reason="Excluded because you asked for different options.",
                evidence_source="conversation.feedback",
            )
        )

    # 8. Deterministic transparent ranking (intent/nutrition relevance strictly FIRST!)
    score = 0.0
    reasons: list[str] = []

    if eligible:
        if attr_bonus > 0:
            score += attr_bonus
            for ar in attr_reasons:
                if ar not in reasons:
                    reasons.append(ar)
        if norm_goals and not nutrition_failed:
            score += max(0.0, nutrition_points)
            if "high_protein" in norm_goals and nutrition["protein_tier"] == "high_indicator":
                reasons.append(f"protein-rich hint ({nutrition['key_ingredients_hint']})")
            elif "high_protein" in norm_goals and nutrition["protein_tier"] == "moderate_indicator":
                reasons.append(f"moderate protein hint ({nutrition['key_ingredients_hint']})")
            if any(g in norm_goals for g in ("zero_sugar", "low_sugar")):
                if nutrition["sugar_tier"] == "savory_no_sugar_added_indicator":
                    reasons.append("savoury dish (sugar unverified)")
                elif nutrition["sugar_tier"] == "uncertain_sauce":
                    reasons.append("sauce sugar uncertain")

        d_norm = max(0.0, min(1.0, (dish.rating - 3.0) / 2.0))
        r_norm = max(0.0, min(1.0, (restaurant.rating - 3.0) / 2.0))
        price_cap = c.max_price if c.max_price and c.max_price > 0 else 700
        p_norm = max(0.0, min(1.0, 1.0 - (dish.price / max(price_cap, 100))))
        eta_norm = max(0.0, min(1.0, 1.0 - (eta_min / 60.0)))

        # Scale generic popularity weights down when nutritional relevance is primary
        if norm_goals:
            score += d_norm * 10.0
            score += r_norm * 6.0
            score += p_norm * (22.0 if c.prefer_cheaper else 8.0)
            score += eta_norm * 6.0
        else:
            score += d_norm * RANK_WEIGHTS["dish_rating"]
            score += r_norm * RANK_WEIGHTS["restaurant_rating"]
            score += p_norm * (34.0 if c.prefer_cheaper else RANK_WEIGHTS["price_value"])
            score += eta_norm * RANK_WEIGHTS["eta_speed"]

        target_spice = c.preferred_spice
        if target_spice is None and c.min_spice is not None:
            target_spice = c.min_spice
        if target_spice is None and c.max_spice is not None:
            target_spice = c.max_spice
        if target_spice is not None:
            sp_diff = abs(dish.spice_level - target_spice)
            sp_norm = max(0.0, 1.0 - sp_diff / 5.0)
            score += sp_norm * (4.0 if norm_goals else RANK_WEIGHTS["spice_match"])
            if sp_diff <= 1 and not norm_goals:
                reasons.append(f"spice {dish.spice_level}/5")
        else:
            score += 0.5 * (4.0 if norm_goals else RANK_WEIGHTS["spice_match"])

        pref_cuisines = [x.lower() for x in (c.preferred_cuisines or [])]
        if c.cuisine and restaurant.cuisine.lower() == c.cuisine.lower():
            score += RANK_WEIGHTS["cuisine_match"]
            reasons.append(f"{restaurant.cuisine}")
        elif restaurant.cuisine.lower() in pref_cuisines:
            score += RANK_WEIGHTS["cuisine_match"]
            reasons.append("preferred cuisine")

        if all_allergens and allergen_data_status == "DECLARED":
            score += 2.0
            reasons.append("allergens checked from metadata")
        elif all_allergens and allergen_data_status == "UNKNOWN_EMPTY":
            reasons.append("allergen metadata incomplete")

        if c.prefer_cheaper:
            reasons.insert(0, f"lower price (₹{dish.price})")
        elif not norm_goals and dish.rating >= 4.4:
            reasons.insert(0, f"high dish rating ({dish.rating})")
        if not norm_goals and eta_min <= 28:
            reasons.append(f"fast ETA ({eta_min}m)")
        if not norm_goals and dish.price <= 220:
            reasons.append(f"good value (₹{dish.price})")

        explanation = (
            "Ranked for " + ", ".join(reasons[:3]) + "."
            if reasons
            else f"Match: ₹{dish.price}, {eta_min}m ETA, {dish.rating}★."
        )
    else:
        failed_names = [ch.name for ch in checks if ch.status == "FAILED"]
        explanation = "Excluded due to: " + ", ".join(failed_names) + "."

    return DishRecommendation(
        dish_id=dish.id,
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        restaurant_cuisine=restaurant.cuisine,
        restaurant_rating=restaurant.rating,
        restaurant_is_open=restaurant.is_open,
        city=restaurant.city,
        name=dish.name,
        veg_type=dish.veg_type,
        jain_friendly=dish.jain_friendly,
        spice_level=dish.spice_level,
        allergens=list(dish.allergens or []),
        allergen_data_status=allergen_data_status,
        price=dish.price,
        prep_minutes=dish.prep_minutes,
        eta_minutes=eta_min,
        eta_source=eta_source,
        distance_km=dist_km,
        rating=dish.rating,
        eligible=eligible,
        has_unknown_safety=has_unknown_safety,
        rank_score=round(score, 2),
        rank_explanation=explanation,
        nutrition=nutrition if norm_goals else None,
        nutrition_match_tier=nutrition_match_tier,
        constraints=checks,
    )


def build_negotiation_options(
    all_candidates: list[tuple[Dish, Restaurant]],
    c: SearchConstraints,
) -> dict[str, Any]:
    """
    When 0 dishes satisfy all constraints, NEVER relax hard constraints (diet/allergens/open).
    Inspect only flexible constraints (budget, ETA, cuisine, spice) to propose concrete options.
    """
    hard_only = SearchConstraints(
        user_diet=c.user_diet,
        user_allergens=c.user_allergens,
        city=c.city,
        user_lat=c.user_lat,
        user_lng=c.user_lng,
        query=None,
        cuisine=None,
        max_price=None,
        max_eta_minutes=None,
        min_rating=None,
        min_spice=None,
        max_spice=None,
    )

    suggestions: list[dict[str, Any]] = []
    if c.max_price is not None:
        relaxed = SearchConstraints(**{**c.__dict__, "max_price": c.max_price + 150})
        cnt = sum(1 for d, r in all_candidates if evaluate_dish(d, r, relaxed).eligible)
        if cnt > 0:
            suggestions.append(
                {
                    "constraint": "budget",
                    "original": f"≤ ₹{c.max_price}",
                    "proposed": f"≤ ₹{c.max_price + 150}",
                    "matching_count": cnt,
                    "label": f"Increase budget to ₹{c.max_price + 150} ({cnt} safe options)",
                }
            )

    if c.max_eta_minutes is not None:
        relaxed = SearchConstraints(**{**c.__dict__, "max_eta_minutes": c.max_eta_minutes + 15})
        cnt = sum(1 for d, r in all_candidates if evaluate_dish(d, r, relaxed).eligible)
        if cnt > 0:
            suggestions.append(
                {
                    "constraint": "eta",
                    "original": f"≤ {c.max_eta_minutes} min",
                    "proposed": f"≤ {c.max_eta_minutes + 15} min",
                    "matching_count": cnt,
                    "label": f"Allow delivery up to {c.max_eta_minutes + 15} min ({cnt} safe options)",
                }
            )

    if c.cuisine:
        relaxed = SearchConstraints(**{**c.__dict__, "cuisine": None})
        cnt = sum(1 for d, r in all_candidates if evaluate_dish(d, r, relaxed).eligible)
        if cnt > 0:
            suggestions.append(
                {
                    "constraint": "cuisine",
                    "original": c.cuisine,
                    "proposed": "Any safe cuisine",
                    "matching_count": cnt,
                    "label": f"Broaden beyond {c.cuisine} ({cnt} safe options keeping your diet & allergies)",
                }
            )

    if c.min_spice is not None:
        relaxed = SearchConstraints(**{**c.__dict__, "min_spice": max(0, c.min_spice - 1)})
        cnt = sum(1 for d, r in all_candidates if evaluate_dish(d, r, relaxed).eligible)
        if cnt > 0:
            suggestions.append(
                {
                    "constraint": "spice",
                    "original": f"Spice ≥ {c.min_spice}",
                    "proposed": f"Spice ≥ {max(0, c.min_spice - 1)}",
                    "matching_count": cnt,
                    "label": f"Relax spice to ≥ {max(0, c.min_spice - 1)} ({cnt} safe options)",
                }
            )

    if c.query:
        relaxed = SearchConstraints(**{**c.__dict__, "query": None})
        cnt = sum(1 for d, r in all_candidates if evaluate_dish(d, r, relaxed).eligible)
        if cnt > 0 and not suggestions:
            suggestions.append(
                {
                    "constraint": "dish_query",
                    "original": c.query,
                    "proposed": "Other safe dishes",
                    "matching_count": cnt,
                    "label": f"View {cnt} safe alternatives matching your diet & allergies",
                }
            )

    hard_safe_count = sum(1 for d, r in all_candidates if evaluate_dish(d, r, hard_only).eligible)
    if not suggestions and hard_safe_count > 0:
        suggestions.append(
            {
                "constraint": "flexible_all",
                "original": "Current filters",
                "proposed": "Keep only diet, allergens & open status",
                "matching_count": hard_safe_count,
                "label": f"Show {hard_safe_count} safe options in {c.city or 'all cities'} (hard restrictions preserved)",
            }
        )

    return {
        "has_exact_match": False,
        "hard_constraints_preserved": {
            "diet": c.user_diet,
            "allergens": c.user_allergens,
            "open_only": not c.include_closed,
        },
        "suggestions": suggestions,
        "requires_user_approval": True,
        "message": (
            "No dish matched every constraint simultaneously. I did NOT relax your dietary or allergy rules. "
            "Approve one of the flexible options below to re-search."
        ),
    }
