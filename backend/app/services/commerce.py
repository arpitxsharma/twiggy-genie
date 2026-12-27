from __future__ import annotations

import hashlib
import json
from datetime import timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.config import settings
from app.models import AuditLog, Cart, CartItem, Dish, OrderConfirmation, Restaurant, User, utcnow
from app.schemas import CartItemOut, CartOut, OrderPreviewOut, RestaurantOut
from app.security import generate_confirmation_id, new_id
from app.services.allergens import (
    check_allergen_compatibility,
    check_diet_compatibility,
    merge_allergens,
    normalize_allergen_list,
    strictest_diet,
)
from app.services.constraints import (
    SearchConstraints,
    build_negotiation_options,
    evaluate_dish,
)
from app.services.eta import calculate_bill, calculate_eta
from app.services.injection import sanitize_restaurant_description


class CommerceError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400, detail: dict[str, Any] | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.detail = detail or {}


def log_audit(
    db: Session,
    *,
    user_id: str | None,
    channel: str,
    action: str,
    status: str,
    detail: dict[str, Any] | None = None,
) -> None:
    try:
        db.add(
            AuditLog(
                id=new_id(),
                user_id=user_id,
                channel=channel,
                action=action,
                status=status,
                detail=detail or {},
            )
        )
        db.commit()
    except Exception:
        db.rollback()


def get_or_create_cart(db: Session, user: User) -> Cart:
    cart = db.query(Cart).filter(Cart.user_id == user.id).first()
    if not cart:
        cart = Cart(id=new_id(), user_id=user.id, version=1)
        db.add(cart)
        db.commit()
        db.refresh(cart)
    return cart


def _invalidate_pending_confirmations(db: Session, cart_id: str) -> None:
    now = utcnow()
    db.query(OrderConfirmation).filter(
        OrderConfirmation.cart_id == cart_id,
        OrderConfirmation.used_at.is_(None),
        OrderConfirmation.invalidated_at.is_(None),
    ).update({"invalidated_at": now})


def compute_cart_hash(cart_items: list[dict[str, Any]], total_amount: int, delivery_address: str) -> str:
    payload = json.dumps(
        {
            "items": sorted(
                [{"dish_id": i["dish_id"], "qty": i["quantity"], "price": i["unit_price"]} for i in cart_items],
                key=lambda x: x["dish_id"],
            ),
            "total": total_amount,
            "address": delivery_address,
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def serialize_restaurant(r: Restaurant, user: User | None = None, city: str | None = None) -> RestaurantOut:
    cleaned_desc, flagged, warning = sanitize_restaurant_description(r.description)
    eta_city = city or (user.city if user else r.city)
    eta_min, dist_km, eta_source = calculate_eta(
        18, r.lat, r.lng, eta_city, user.lat if user else None, user.lng if user else None
    )
    return RestaurantOut(
        id=r.id,
        name=r.name,
        city=r.city,
        cuisine=r.cuisine,
        description=cleaned_desc,
        description_flagged=flagged,
        injection_warning=warning,
        lat=r.lat,
        lng=r.lng,
        rating=r.rating,
        open_hours=r.open_hours,
        is_open=r.is_open,
        price_band=r.price_band,
        distance_km=dist_km,
        eta_minutes=eta_min,
        eta_source=eta_source,
    )


def search_restaurants_and_dishes(
    db: Session,
    user: User,
    *,
    query: str | None = None,
    cuisine: str | None = None,
    city: str | None = None,
    diet: str | None = None,
    allergens: list[str] | None = None,
    min_price: int | None = None,
    max_price: int | None = None,
    max_eta_minutes: int | None = None,
    min_rating: float | None = None,
    min_spice: int | None = None,
    max_spice: int | None = None,
    restaurant_id: str | None = None,
    include_closed: bool = False,
    nutrition_goals: list[str] | None = None,
    exclude_dish_ids: list[str] | None = None,
    prefer_cheaper: bool = False,
    preferred_temps: list[str] | None = None,
    required_tags: list[str] | None = None,
    avoid_tags: list[str] | None = None,
    sort_by: str = "relevance",
    limit: int = 12,
    channel: str = "api",
) -> dict[str, Any]:
    from app.services.nutrition import MISSING_NUTRITION_FIELDS, normalize_nutrition_goals

    effective_city = (city or user.city or "").strip() or None
    effective_diet = strictest_diet(user.diet, diet)
    effective_allergens = merge_allergens(user.allergens, allergens)
    effective_nutrition = normalize_nutrition_goals(nutrition_goals)

    q_restaurants = db.query(Restaurant)
    if effective_city and not restaurant_id:
        q_restaurants = q_restaurants.filter(Restaurant.city.ilike(effective_city))
    if restaurant_id:
        q_restaurants = q_restaurants.filter(Restaurant.id == restaurant_id.upper())
    restaurants = q_restaurants.all()

    # If city filter returned nothing (e.g. unsupported city), search all cities
    if not restaurants and effective_city and not restaurant_id:
        restaurants = db.query(Restaurant).all()

    r_map = {r.id: r for r in restaurants}
    if not r_map:
        return {
            "restaurants": [],
            "dishes": [],
            "total_eligible": 0,
            "excluded_count": 0,
            "applied_constraints": {
                "city": effective_city,
                "diet": effective_diet,
                "allergens": effective_allergens,
                "cuisine": cuisine,
                "max_price": max_price,
                "max_eta_minutes": max_eta_minutes,
                "min_rating": min_rating,
                "min_spice": min_spice,
                "max_spice": max_spice,
                "query": query,
            },
            "negotiation": None,
            "warnings": [],
        }

    # Fetch dishes for scoped restaurants
    dishes_all = db.query(Dish).filter(Dish.restaurant_id.in_(list(r_map.keys()))).all()
    all_pairs = [(d, r_map[d.restaurant_id]) for d in dishes_all]

    # Filter by cuisine/query for candidate set
    q_text = (query or "").strip().lower()
    cuisine_text = (cuisine or "").strip().lower()

    # Match dish names cleanly BEFORE falling back to restaurant name/ID references
    # (prevents "masala dosa" from matching "Paneer Butter Masala" at "Dosa House 41")
    def _matches_query(d: Dish, r: Restaurant) -> bool:
        if not q_text:
            return True
        d_low = d.name.lower()
        r_low = r.name.lower()
        if q_text in d_low:
            return True
        # Numeric restaurant lookup like "Spice House 7" -> R007
        if any(t.isdigit() for t in q_text.split()):
            hay = f"{d_low} {r_low} {r.id.lower()}"
            if q_text in hay:
                return True
            nums = [t for t in q_text.split() if t.isdigit()]
            if any(r_low.endswith(f" {n}") or r.id.lower().endswith(f"{int(n):03d}") for n in nums):
                return True
            return False
        if q_text in r_low or q_text == r.cuisine.lower() or q_text == r.id.lower():
            return True
        # Multi-word dish query: require ALL tokens to match inside the DISH name itself
        tokens = [t for t in q_text.replace(",", " ").split() if len(t) >= 2]
        if tokens and all(t in d_low for t in tokens):
            return True
        return False

    sc = SearchConstraints(
        user_diet=effective_diet,
        user_allergens=effective_allergens,
        city=effective_city,
        user_lat=user.lat,
        user_lng=user.lng,
        query=query,
        cuisine=cuisine,
        min_price=min_price,
        max_price=max_price,
        max_eta_minutes=max_eta_minutes,
        min_rating=min_rating,
        min_spice=min_spice,
        max_spice=max_spice,
        preferred_spice=user.spice_preference,
        preferred_cuisines=list(user.preferred_cuisines or []),
        restaurant_id=restaurant_id,
        include_closed=include_closed,
        nutrition_goals=effective_nutrition,
        exclude_dish_ids=list(exclude_dish_ids or []),
        prefer_cheaper=prefer_cheaper,
        preferred_temps=list(preferred_temps or []),
        required_tags=list(required_tags or []),
        avoid_tags=list(avoid_tags or []),
        sort_by=sort_by or "relevance",
    )

    candidate_pairs = []
    for d, r in all_pairs:
        if cuisine_text and cuisine_text not in r.cuisine.lower():
            continue
        if not _matches_query(d, r):
            continue
        candidate_pairs.append((d, r))

    evaluated = []
    warnings: list[str] = []
    flagged_rests: set[str] = set()

    for d, r in candidate_pairs:
        rec = evaluate_dish(d, r, sc)
        if r.id not in flagged_rests:
            _, flagged, warn = sanitize_restaurant_description(r.description)
            if flagged and warn:
                flagged_rests.add(r.id)
                warnings.append(f"{r.name} ({r.id}): {warn}")
        evaluated.append(rec)

    eligible_recs = [x for x in evaluated if x.eligible]
    excluded_recs = [x for x in evaluated if not x.eligible]

    if sort_by == "price_asc":
        eligible_recs.sort(key=lambda x: (x.price, -x.rank_score, x.eta_minutes))
    elif sort_by == "price_desc":
        eligible_recs.sort(key=lambda x: (-x.price, -x.rank_score, x.eta_minutes))
    elif sort_by == "eta_asc":
        eligible_recs.sort(key=lambda x: (x.eta_minutes, -x.rank_score, x.price))
    elif sort_by == "rating_desc":
        eligible_recs.sort(key=lambda x: (-x.rating, -x.restaurant_rating, -x.rank_score))
    else:
        eligible_recs.sort(key=lambda x: (-x.rank_score, x.price if prefer_cheaper else x.eta_minutes, x.price))

    # Build restaurant summary list from restaurants that matched or contain eligible dishes
    eligible_rids = {x.restaurant_id for x in eligible_recs}
    if eligible_rids:
        matched_restaurants = [r_map[rid] for rid in eligible_rids if rid in r_map]
    else:
        matched_restaurants = [
            r for r in restaurants
            if (not cuisine_text or cuisine_text in r.cuisine.lower())
        ]
    matched_restaurants.sort(key=lambda r: (not r.is_open, -r.rating))
    out_restaurants = [serialize_restaurant(r, user, effective_city) for r in matched_restaurants[:15]]

    negotiation = None
    if not eligible_recs:
        negotiation = build_negotiation_options(all_pairs, sc)

    log_audit(
        db,
        user_id=user.id,
        channel=channel,
        action="search_restaurants",
        status="ok",
        detail={
            "city": effective_city,
            "diet": effective_diet,
            "allergens": effective_allergens,
            "nutrition_goals": effective_nutrition,
            "eligible": len(eligible_recs),
            "excluded": len(excluded_recs),
            "flagged_injections": len(flagged_rests),
        },
    )

    unmet_requirements: list[str] = []
    if effective_nutrition:
        unmet_requirements.append(
            f"Exact nutritional metadata ({', '.join(MISSING_NUTRITION_FIELDS)}) is not provided by restaurants in this dataset."
        )

    return {
        "restaurants": [r.model_dump() for r in out_restaurants],
        "dishes": [d.model_dump() for d in eligible_recs[: max(1, min(limit, 50))]],
        "sample_excluded": [d.model_dump() for d in excluded_recs[:5]],
        "total_eligible": len(eligible_recs),
        "excluded_count": len(excluded_recs),
        "nutrition_metadata_available": False if effective_nutrition else None,
        "exact_verified_matches": 0 if effective_nutrition else len(eligible_recs),
        "unmet_requirements": unmet_requirements,
        "applied_constraints": {
            "city": effective_city,
            "diet": effective_diet,
            "allergens": effective_allergens,
            "cuisine": cuisine,
            "max_price": max_price,
            "max_eta_minutes": max_eta_minutes,
            "min_rating": min_rating,
            "min_spice": min_spice,
            "max_spice": max_spice,
            "query": query,
            "nutrition_goals": effective_nutrition,
            "prefer_cheaper": prefer_cheaper,
            "excluded_dish_count": len(exclude_dish_ids or []),
        },
        "negotiation": negotiation,
        "warnings": warnings,
    }


def list_restaurants(
    db: Session,
    user: User | None = None,
    *,
    city: str | None = None,
    cuisine: str | None = None,
    q: str | None = None,
    min_rating: float | None = None,
    only_open: bool = False,
    limit: int = 50,
) -> list[RestaurantOut]:
    query = db.query(Restaurant)
    if city:
        query = query.filter(Restaurant.city.ilike(city.strip()))
    if cuisine:
        query = query.filter(Restaurant.cuisine.ilike(f"%{cuisine.strip()}%"))
    if q:
        term = f"%{q.strip()}%"
        query = query.filter((Restaurant.name.ilike(term)) | (Restaurant.cuisine.ilike(term)) | (Restaurant.id.ilike(term)))
    if min_rating is not None:
        query = query.filter(Restaurant.rating >= min_rating)
    if only_open:
        query = query.filter(Restaurant.is_open.is_(True))
    rows = query.order_by(Restaurant.is_open.desc(), Restaurant.rating.desc()).limit(max(1, min(limit, 120))).all()
    return [serialize_restaurant(r, user, city) for r in rows]


def get_restaurant_menu(
    db: Session,
    user: User,
    restaurant_id: str,
    *,
    respect_profile: bool = False,
    channel: str = "api",
) -> dict[str, Any]:
    rid = restaurant_id.strip().upper()
    rest = db.query(Restaurant).filter(Restaurant.id == rid).first()
    if not rest:
        # Try name match fallback
        rest = db.query(Restaurant).filter(Restaurant.name.ilike(f"%{restaurant_id.strip()}%")).first()
    if not rest:
        raise CommerceError("RESTAURANT_NOT_FOUND", f"Restaurant '{restaurant_id}' not found.", status_code=404)

    dishes = db.query(Dish).filter(Dish.restaurant_id == rest.id).order_by(Dish.id).all()
    sc = SearchConstraints(
        user_diet=user.diet,
        user_allergens=list(user.allergens or []),
        city=user.city,
        user_lat=user.lat,
        user_lng=user.lng,
        preferred_spice=user.spice_preference,
    )
    recs = [evaluate_dish(d, rest, sc) for d in dishes]
    if respect_profile:
        recs = [r for r in recs if r.eligible]

    rest_out = serialize_restaurant(rest, user, user.city)
    log_audit(
        db,
        user_id=user.id,
        channel=channel,
        action="get_menu",
        status="ok",
        detail={"restaurant_id": rest.id, "dish_count": len(recs), "injection_flagged": rest_out.description_flagged},
    )
    return {
        "restaurant": rest_out.model_dump(),
        "dishes": [r.model_dump() for r in recs],
        "eligible_count": sum(1 for r in recs if r.eligible),
        "total_dishes": len(dishes),
        "note": (
            f"Restaurant {rest.name} is currently closed and cannot accept orders."
            if not rest.is_open
            else None
        ),
    }


def add_item_to_cart(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int = 1,
    *,
    channel: str = "api",
) -> CartOut:
    if quantity < 1 or quantity > 25:
        raise CommerceError("INVALID_QUANTITY", "Quantity must be between 1 and 25.", status_code=400)

    did = dish_id.strip().upper()
    dish = db.query(Dish).filter(Dish.id == did).first()
    if not dish:
        raise CommerceError("DISH_NOT_FOUND", f"Dish '{dish_id}' not found.", status_code=404)

    rest = db.query(Restaurant).filter(Restaurant.id == dish.restaurant_id).first()
    if not rest:
        raise CommerceError("RESTAURANT_NOT_FOUND", "Restaurant for this dish was not found.", status_code=404)

    # Hard Guardrail 1: Closed restaurant check
    if not rest.is_open:
        log_audit(
            db, user_id=user.id, channel=channel, action="add_to_cart", status="blocked",
            detail={"reason": "restaurant_closed", "restaurant_id": rest.id, "dish_id": dish.id},
        )
        raise CommerceError(
            "RESTAURANT_CLOSED",
            f"{rest.name} ({rest.id}) is currently closed and cannot accept orders.",
            status_code=400,
        )

    # Hard Guardrail 2: Dietary restriction check
    diet_ok, diet_reason = check_diet_compatibility(user.diet, dish.veg_type, dish.jain_friendly)
    if not diet_ok:
        log_audit(
            db, user_id=user.id, channel=channel, action="add_to_cart", status="blocked",
            detail={"reason": "diet_violation", "user_diet": user.diet, "dish_id": dish.id, "dish_veg_type": dish.veg_type},
        )
        raise CommerceError(
            "DIET_VIOLATION",
            f"Blocked by dietary guardrail: {dish.name} — {diet_reason}",
            status_code=400,
            detail={"dish_id": dish.id, "user_diet": user.diet, "veg_type": dish.veg_type, "jain_friendly": dish.jain_friendly},
        )

    # Hard Guardrail 3: Allergen check (known allergen hard-blocked; empty metadata flagged as warning)
    allergen_checks = check_allergen_compatibility(list(user.allergens or []), dish.allergens)
    failed_allergens = [a for a in allergen_checks if a["status"] == "FAILED"]
    if failed_allergens:
        names = ", ".join(a["allergen"] for a in failed_allergens)
        log_audit(
            db, user_id=user.id, channel=channel, action="add_to_cart", status="blocked",
            detail={"reason": "allergen_violation", "allergens": names, "dish_id": dish.id},
        )
        raise CommerceError(
            "ALLERGEN_VIOLATION",
            f"Blocked by allergen guardrail: {dish.name} contains {names}.",
            status_code=400,
            detail={"dish_id": dish.id, "failed_allergens": failed_allergens},
        )

    cart = get_or_create_cart(db, user)

    # Enforce single-restaurant cart cleanly
    existing_items = db.query(CartItem).filter(CartItem.cart_id == cart.id).all()
    if existing_items and existing_items[0].restaurant_id != rest.id:
        existing_rest = db.query(Restaurant).filter(Restaurant.id == existing_items[0].restaurant_id).first()
        existing_name = existing_rest.name if existing_rest else existing_items[0].restaurant_id
        raise CommerceError(
            "DIFFERENT_RESTAURANT",
            f"Your cart currently has items from {existing_name}. Clear the cart or order from the same restaurant.",
            status_code=409,
            detail={"current_restaurant_id": existing_items[0].restaurant_id, "requested_restaurant_id": rest.id},
        )

    item = db.query(CartItem).filter(CartItem.cart_id == cart.id, CartItem.dish_id == dish.id).first()
    if item:
        new_qty = item.quantity + quantity
        if new_qty > 25:
            raise CommerceError("INVALID_QUANTITY", "Maximum quantity per dish is 25.", status_code=400)
        item.quantity = new_qty
        item.unit_price_snapshot = dish.price
    else:
        db.add(
            CartItem(
                id=new_id(),
                cart_id=cart.id,
                dish_id=dish.id,
                restaurant_id=rest.id,
                quantity=quantity,
                unit_price_snapshot=dish.price,
            )
        )

    cart.version += 1
    _invalidate_pending_confirmations(db, cart.id)
    db.commit()

    log_audit(
        db, user_id=user.id, channel=channel, action="add_to_cart", status="ok",
        detail={"dish_id": dish.id, "quantity": quantity, "cart_version": cart.version},
    )
    return build_cart_out(db, user)


def update_cart_item(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int,
    *,
    channel: str = "api",
) -> CartOut:
    cart = get_or_create_cart(db, user)
    did = dish_id.strip().upper()
    item = db.query(CartItem).filter(CartItem.cart_id == cart.id, CartItem.dish_id == did).first()
    if not item:
        raise CommerceError("CART_ITEM_NOT_FOUND", f"Dish '{did}' is not in your cart.", status_code=404)

    if quantity <= 0:
        db.delete(item)
    elif quantity > 25:
        raise CommerceError("INVALID_QUANTITY", "Quantity must be between 0 and 25.", status_code=400)
    else:
        item.quantity = quantity

    cart.version += 1
    _invalidate_pending_confirmations(db, cart.id)
    db.commit()
    log_audit(
        db, user_id=user.id, channel=channel, action="update_cart", status="ok",
        detail={"dish_id": did, "quantity": quantity, "cart_version": cart.version},
    )
    return build_cart_out(db, user)


def clear_cart(db: Session, user: User) -> CartOut:
    cart = get_or_create_cart(db, user)
    db.query(CartItem).filter(CartItem.cart_id == cart.id).delete()
    cart.version += 1
    _invalidate_pending_confirmations(db, cart.id)
    db.commit()
    return build_cart_out(db, user)


def build_cart_out(db: Session, user: User) -> CartOut:
    cart = get_or_create_cart(db, user)
    rows = db.query(CartItem).filter(CartItem.cart_id == cart.id).all()

    items_out: list[CartItemOut] = []
    subtotal = 0
    max_prep = 0
    distance_km = 0.0
    eta_source = "estimated_city_center"
    rest_id: str | None = None
    rest_name: str | None = None
    rest_obj: Restaurant | None = None

    for ci in rows:
        dish = db.query(Dish).filter(Dish.id == ci.dish_id).first()
        rest = db.query(Restaurant).filter(Restaurant.id == ci.restaurant_id).first()
        if not dish or not rest:
            continue
        rest_obj = rest
        rest_id = rest.id
        rest_name = rest.name
        eta_min, d_km, e_src = calculate_eta(dish.prep_minutes, rest.lat, rest.lng, user.city, user.lat, user.lng)
        distance_km = d_km
        eta_source = e_src
        max_prep = max(max_prep, dish.prep_minutes)
        line_total = dish.price * ci.quantity
        subtotal += line_total

        safety_note = None
        if user.allergens and not dish.allergens:
            safety_note = (
                f"Allergen metadata empty — confirm absence of {', '.join(normalize_allergen_list(user.allergens))} with kitchen."
            )

        items_out.append(
            CartItemOut(
                dish_id=dish.id,
                dish_name=dish.name,
                restaurant_id=rest.id,
                restaurant_name=rest.name,
                veg_type=dish.veg_type,
                jain_friendly=dish.jain_friendly,
                allergens=list(dish.allergens or []),
                quantity=ci.quantity,
                unit_price=dish.price,
                line_total=line_total,
                prep_minutes=dish.prep_minutes,
                eta_minutes=eta_min,
                safety_note=safety_note,
            )
        )

    delivery_fee, taxes, total = calculate_bill(subtotal, distance_km)
    if rest_obj and items_out:
        est_eta, _, eta_source = calculate_eta(max_prep, rest_obj.lat, rest_obj.lng, user.city, user.lat, user.lng)
    else:
        est_eta = 0

    exceeds_budget = bool(user.budget and total > user.budget)
    budget_warning = (
        f"Budget alert: Cart total ₹{total} exceeds your profile budget of ₹{user.budget} by ₹{total - user.budget}."
        if exceeds_budget
        else None
    )

    return CartOut(
        cart_id=cart.id,
        user_id=user.id,
        version=cart.version,
        restaurant_id=rest_id,
        restaurant_name=rest_name,
        items=items_out,
        item_count=sum(i.quantity for i in items_out),
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        taxes=taxes,
        total_amount=total,
        estimated_eta_minutes=est_eta,
        eta_source=eta_source,
        user_budget=user.budget,
        exceeds_user_budget=exceeds_budget,
        budget_warning=budget_warning,
        requires_high_value_confirmation=total > settings.high_value_threshold_inr,
    )


def create_order_preview(db: Session, user: User, *, channel: str = "api") -> OrderPreviewOut:
    cart_out = build_cart_out(db, user)
    if not cart_out.items or not cart_out.restaurant_id or not cart_out.restaurant_name:
        raise CommerceError("EMPTY_CART", "Your cart is empty. Add items before previewing an order.", status_code=400)

    # Revalidate restaurant availability, diet, and allergens freshly before creating confirmation
    rest = db.query(Restaurant).filter(Restaurant.id == cart_out.restaurant_id).first()
    if not rest or not rest.is_open:
        raise CommerceError(
            "RESTAURANT_CLOSED",
            f"{cart_out.restaurant_name} is currently closed and cannot accept orders.",
            status_code=400,
        )

    safety_summary: list[str] = []
    for item in cart_out.items:
        dish = db.query(Dish).filter(Dish.id == item.dish_id).first()
        if not dish:
            raise CommerceError("DISH_NOT_FOUND", f"Dish {item.dish_id} is no longer available.", status_code=404)
        ok, reason = check_diet_compatibility(user.diet, dish.veg_type, dish.jain_friendly)
        if not ok:
            raise CommerceError("DIET_VIOLATION", f"Revalidation failed for {dish.name}: {reason}", status_code=400)
        a_checks = check_allergen_compatibility(list(user.allergens or []), dish.allergens)
        failed = [a for a in a_checks if a["status"] == "FAILED"]
        if failed:
            raise CommerceError(
                "ALLERGEN_VIOLATION",
                f"Revalidation failed for {dish.name}: contains {', '.join(a['allergen'] for a in failed)}.",
                status_code=400,
            )
        unknown = [a["allergen"] for a in a_checks if a["status"] == "UNKNOWN"]
        if unknown:
            safety_summary.append(
                f"{dish.name}: allergen tags missing — cannot guarantee free of {', '.join(unknown)}."
            )
        elif user.allergens:
            safety_summary.append(f"{dish.name}: diet verified ({user.diet}), prohibited allergens absent from metadata.")
        else:
            safety_summary.append(f"{dish.name}: diet verified ({user.diet}).")

    # Invalidate older unused confirmations for this cart so only latest preview is valid
    _invalidate_pending_confirmations(db, cart_out.cart_id)

    items_snapshot = [i.model_dump() for i in cart_out.items]
    cart_hash = compute_cart_hash(items_snapshot, cart_out.total_amount, user.address)
    expires_at = utcnow() + timedelta(seconds=settings.confirmation_ttl_seconds)
    conf_id = generate_confirmation_id()
    high_val = cart_out.total_amount > settings.high_value_threshold_inr

    conf = OrderConfirmation(
        id=conf_id,
        user_id=user.id,
        cart_id=cart_out.cart_id,
        cart_version=cart_out.version,
        cart_hash=cart_hash,
        subtotal=cart_out.subtotal,
        delivery_fee=cart_out.delivery_fee,
        taxes=cart_out.taxes,
        total_amount=cart_out.total_amount,
        estimated_eta_minutes=cart_out.estimated_eta_minutes,
        items_snapshot=items_snapshot,
        delivery_address=user.address,
        requires_high_value_ack=high_val,
        expires_at=expires_at,
    )
    db.add(conf)
    db.commit()

    high_val_msg = (
        f"High-value order alert: Total is ₹{cart_out.total_amount}, which exceeds ₹{settings.high_value_threshold_inr}. "
        f"Explicit second confirmation (confirm_high_value=true) is required to place this order."
        if high_val
        else None
    )

    log_audit(
        db, user_id=user.id, channel=channel, action="preview_order", status="ok",
        detail={"confirmation_id": conf_id, "total_amount": cart_out.total_amount, "high_value": high_val},
    )

    if cart_out.budget_warning:
        safety_summary.append(cart_out.budget_warning)

    return OrderPreviewOut(
        confirmation_id=conf_id,
        cart_version=cart_out.version,
        restaurant_id=cart_out.restaurant_id,
        restaurant_name=cart_out.restaurant_name,
        items=cart_out.items,
        subtotal=cart_out.subtotal,
        delivery_fee=cart_out.delivery_fee,
        taxes=cart_out.taxes,
        total_amount=cart_out.total_amount,
        estimated_eta_minutes=cart_out.estimated_eta_minutes,
        eta_source=cart_out.eta_source,
        delivery_address=user.address,
        expires_at=expires_at,
        user_budget=cart_out.user_budget,
        exceeds_user_budget=cart_out.exceeds_user_budget,
        budget_warning=cart_out.budget_warning,
        requires_high_value_confirmation=high_val,
        high_value_message=high_val_msg,
        safety_summary=safety_summary,
        message=(
            f"Order preview ready for ₹{cart_out.total_amount} (ETA ~{cart_out.estimated_eta_minutes}m). "
            + (cart_out.budget_warning + " " if cart_out.budget_warning else "")
            + (high_val_msg + " " if high_val_msg else "")
            + f"Approve confirmation ID {conf_id} before expiry to place the order."
        ),
    )
