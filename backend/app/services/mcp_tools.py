from __future__ import annotations

"""
Canonical implementation of the 8 required Twiggy MCP tools.
Used identically by:
  1. Remote Streamable HTTP MCP Server (/mcp)
  2. Genie AI Agent (/api/chat/stream)

Every call enforces per-user authentication and deterministic backend guardrails.
"""

from typing import Any
from sqlalchemy.orm import Session

from app.models import User
from app.services.commerce import (
    CommerceError,
    add_item_to_cart,
    build_cart_out,
    create_order_preview,
    get_restaurant_menu,
    search_restaurants_and_dishes,
    update_cart_item,
)
from app.services.orders import (
    cancel_user_order,
    get_user_order,
    place_order_with_confirmation,
)

MCP_TOOL_NAMES = [
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
]


def _err(e: CommerceError) -> dict[str, Any]:
    return {
        "ok": False,
        "error": {
            "code": e.code,
            "message": e.message,
            **e.detail,
        },
    }


def tool_search_restaurants(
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
    nutrition_goals: list[str] | None = None,
    exclude_dish_ids: list[str] | None = None,
    prefer_cheaper: bool = False,
    preferred_temps: list[str] | None = None,
    required_tags: list[str] | None = None,
    avoid_tags: list[str] | None = None,
    sort_by: str = "relevance",
    limit: int = 10,
    channel: str = "mcp",
) -> dict[str, Any]:
    result = search_restaurants_and_dishes(
        db,
        user,
        query=query,
        cuisine=cuisine,
        city=city,
        diet=diet,
        allergens=allergens,
        min_price=min_price,
        max_price=max_price,
        max_eta_minutes=max_eta_minutes,
        min_rating=min_rating,
        min_spice=min_spice,
        max_spice=max_spice,
        nutrition_goals=nutrition_goals,
        exclude_dish_ids=exclude_dish_ids,
        prefer_cheaper=prefer_cheaper,
        preferred_temps=preferred_temps,
        required_tags=required_tags,
        avoid_tags=avoid_tags,
        sort_by=sort_by,
        limit=limit,
        channel=channel,
    )
    return {"ok": True, **result}


def tool_get_menu(
    db: Session,
    user: User,
    *,
    restaurant_id: str,
    respect_profile: bool = False,
    channel: str = "mcp",
) -> dict[str, Any]:
    try:
        result = get_restaurant_menu(db, user, restaurant_id, respect_profile=respect_profile, channel=channel)
        return {"ok": True, **result}
    except CommerceError as e:
        return _err(e)


def tool_add_to_cart(
    db: Session,
    user: User,
    *,
    dish_id: str,
    quantity: int = 1,
    channel: str = "mcp",
) -> dict[str, Any]:
    try:
        cart = add_item_to_cart(db, user, dish_id, quantity, channel=channel)
        return {"ok": True, "cart": cart.model_dump()}
    except CommerceError as e:
        return _err(e)


def tool_update_cart_quantity(
    db: Session,
    user: User,
    *,
    dish_id: str,
    quantity: int,
    channel: str = "mcp",
) -> dict[str, Any]:
    try:
        cart = update_cart_item(db, user, dish_id, quantity, channel=channel)
        return {"ok": True, "cart": cart.model_dump()}
    except CommerceError as e:
        return _err(e)


def tool_view_cart(db: Session, user: User) -> dict[str, Any]:
    cart = build_cart_out(db, user)
    return {"ok": True, "cart": cart.model_dump()}


def tool_preview_order(db: Session, user: User, *, channel: str = "mcp") -> dict[str, Any]:
    try:
        preview = create_order_preview(db, user, channel=channel)
        return {"ok": True, "preview": preview.model_dump(mode="json")}
    except CommerceError as e:
        return _err(e)


def tool_place_order(
    db: Session,
    user: User,
    *,
    confirmation_id: str,
    confirm_high_value: bool = False,
    idempotency_key: str | None = None,
    channel: str = "mcp",
) -> dict[str, Any]:
    try:
        order = place_order_with_confirmation(
            db,
            user,
            confirmation_id,
            confirm_high_value=confirm_high_value,
            idempotency_key=idempotency_key,
            channel=channel,
        )
        return {"ok": True, "order": order.model_dump(mode="json")}
    except CommerceError as e:
        return _err(e)


def tool_track_order(
    db: Session,
    user: User,
    *,
    order_id: str,
    channel: str = "mcp",
) -> dict[str, Any]:
    try:
        order = get_user_order(db, user, order_id, channel=channel)
        return {"ok": True, "order": order.model_dump(mode="json")}
    except CommerceError as e:
        return _err(e)


def tool_cancel_order(
    db: Session,
    user: User,
    *,
    order_id: str,
    reason: str = "Cancelled by user",
    channel: str = "mcp",
) -> dict[str, Any]:
    try:
        order = cancel_user_order(db, user, order_id, reason=reason, channel=channel)
        return {"ok": True, "order": order.model_dump(mode="json")}
    except CommerceError as e:
        return _err(e)


# OpenAPI/Gemini-compatible function declarations for the exact 8 MCP tools
GEMINI_TOOL_DECLARATIONS: list[dict[str, Any]] = [
    {
        "name": "search_restaurants",
        "description": "Search open restaurants and dishes filtered strictly by the user's diet and allergens. Returns Constraint Ledger evidence and negotiation options when no exact match exists.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {"type": "STRING", "description": "Dish or restaurant keywords (e.g. 'paneer biryani', 'dosa', 'R007')"},
                "cuisine": {"type": "STRING", "description": "Cuisine name (South Indian, North Indian, Chinese, Biryani, Desserts, Healthy, Seafood, Street Food)"},
                "city": {"type": "STRING", "description": "City name (defaults to user profile city)"},
                "max_price": {"type": "INTEGER", "description": "Maximum price per dish in INR"},
                "max_eta_minutes": {"type": "INTEGER", "description": "Maximum delivery ETA in minutes"},
                "min_rating": {"type": "NUMBER", "description": "Minimum dish/restaurant rating"},
                "min_spice": {"type": "INTEGER", "description": "Minimum spice level 0-5 (use 3 or 4 for spicy)"},
                "max_spice": {"type": "INTEGER", "description": "Maximum spice level 0-5 (use 1 or 2 for mild/light)"},
                "nutrition_goals": {
                    "type": "ARRAY",
                    "items": {"type": "STRING"},
                    "description": "Nutritional preferences such as zero_sugar, low_sugar, high_protein, low_carb (estimated from ingredients; never claimed macro-verified).",
                },
                "exclude_dish_ids": {
                    "type": "ARRAY",
                    "items": {"type": "STRING"},
                    "description": "Dish IDs to exclude when the user rejects prior suggestions.",
                },
                "prefer_cheaper": {"type": "BOOLEAN", "description": "Boost lower-priced dishes when user asks for cheaper options."},
                "limit": {"type": "INTEGER", "description": "Max dishes to return"},
            },
        },
    },
    {
        "name": "get_menu",
        "description": "Retrieve menu dishes for a restaurant ID (e.g. R001) or name.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "restaurant_id": {"type": "STRING", "description": "Restaurant ID like R001"},
                "respect_profile": {"type": "BOOLEAN", "description": "Only include dishes matching user diet and allergens"},
            },
            "required": ["restaurant_id"],
        },
    },
    {
        "name": "add_to_cart",
        "description": "Add a dish to the authenticated user's cart. Enforces open status, diet, and allergen guardrails.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "dish_id": {"type": "STRING", "description": "Dish ID like D0001"},
                "quantity": {"type": "INTEGER", "description": "Quantity 1-25"},
            },
            "required": ["dish_id"],
        },
    },
    {
        "name": "view_cart",
        "description": "Return the authenticated user's current cart with itemized bill and ETA.",
        "parameters": {"type": "OBJECT", "properties": {}},
    },
    {
        "name": "preview_order",
        "description": "Generate a fresh order preview and a one-time confirmation_id bound to the current cart. Required before place_order.",
        "parameters": {"type": "OBJECT", "properties": {}},
    },
    {
        "name": "place_order",
        "description": "Place an order ONLY after explicit human approval of the preview confirmation_id. Orders above INR 2000 also require confirm_high_value=true.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "confirmation_id": {"type": "STRING"},
                "confirm_high_value": {"type": "BOOLEAN"},
                "idempotency_key": {"type": "STRING"},
            },
            "required": ["confirmation_id"],
        },
    },
    {
        "name": "track_order",
        "description": "Track an existing order owned by the authenticated user.",
        "parameters": {
            "type": "OBJECT",
            "properties": {"order_id": {"type": "STRING"}},
            "required": ["order_id"],
        },
    },
    {
        "name": "cancel_order",
        "description": "Cancel an order owned by the authenticated user if still in PLACED or ACCEPTED state.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "order_id": {"type": "STRING"},
                "reason": {"type": "STRING"},
            },
            "required": ["order_id"],
        },
    },
]
