from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.routers.auth import get_current_user, get_optional_user
from app.schemas import (
    CancelOrderRequest,
    CartAddRequest,
    CartOut,
    CartUpdateRequest,
    OrderOut,
    OrderPreviewOut,
    PlaceOrderRequest,
    RestaurantOut,
)
from app.services.commerce import (
    CommerceError,
    add_item_to_cart,
    build_cart_out,
    clear_cart,
    create_order_preview,
    get_restaurant_menu,
    list_restaurants,
    search_restaurants_and_dishes,
    update_cart_item,
)
from app.services.orders import (
    cancel_user_order,
    get_user_order,
    list_user_orders,
    place_order_with_confirmation,
)

router = APIRouter(prefix="/api", tags=["commerce"])


def _http_err(err: CommerceError) -> HTTPException:
    return HTTPException(
        status_code=err.status_code,
        detail={"code": err.code, "message": err.message, **err.detail},
    )


@router.get("/restaurants", response_model=list[RestaurantOut])
def get_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    q: str | None = None,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    only_open: bool = False,
    limit: int = Query(default=50, ge=1, le=120),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return list_restaurants(db, user, city=city, cuisine=cuisine, q=q, min_rating=min_rating, only_open=only_open, limit=limit)


@router.get("/restaurants/{restaurant_id}")
def get_restaurant_detail(
    restaurant_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return get_restaurant_menu(db, user, restaurant_id, respect_profile=False, channel="api")
    except CommerceError as e:
        raise _http_err(e)


@router.get("/restaurants/{restaurant_id}/menu")
def get_menu_route(
    restaurant_id: str,
    respect_profile: bool = False,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return get_restaurant_menu(db, user, restaurant_id, respect_profile=respect_profile, channel="api")
    except CommerceError as e:
        raise _http_err(e)


@router.get("/search")
def search_route(
    q: str | None = None,
    cuisine: str | None = None,
    city: str | None = None,
    diet: str | None = None,
    allergens: str | None = None,
    max_price: int | None = Query(default=None, ge=1),
    max_eta_minutes: int | None = Query(default=None, ge=5),
    min_rating: float | None = Query(default=None, ge=0, le=5),
    min_spice: int | None = Query(default=None, ge=0, le=5),
    max_spice: int | None = Query(default=None, ge=0, le=5),
    nutrition_goals: str | None = None,
    prefer_cheaper: bool = False,
    limit: int = Query(default=15, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    al_list = [x.strip() for x in allergens.split(",") if x.strip()] if allergens else None
    ng_list = [x.strip() for x in nutrition_goals.split(",") if x.strip()] if nutrition_goals else None
    return search_restaurants_and_dishes(
        db,
        user,
        query=q,
        cuisine=cuisine,
        city=city,
        diet=diet,
        allergens=al_list,
        max_price=max_price,
        max_eta_minutes=max_eta_minutes,
        min_rating=min_rating,
        min_spice=min_spice,
        max_spice=max_spice,
        nutrition_goals=ng_list,
        prefer_cheaper=prefer_cheaper,
        limit=limit,
        channel="api",
    )


@router.get("/cart", response_model=CartOut)
def get_cart_route(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return build_cart_out(db, user)


@router.post("/cart/items", response_model=CartOut)
def add_cart_item_route(
    payload: CartAddRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return add_item_to_cart(db, user, payload.dish_id, payload.quantity, channel="api")
    except CommerceError as e:
        raise _http_err(e)


@router.patch("/cart/items/{dish_id}", response_model=CartOut)
def update_cart_item_route(
    dish_id: str,
    payload: CartUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return update_cart_item(db, user, dish_id, payload.quantity, channel="api")
    except CommerceError as e:
        raise _http_err(e)


@router.delete("/cart/items/{dish_id}", response_model=CartOut)
def remove_cart_item_route(
    dish_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return update_cart_item(db, user, dish_id, 0, channel="api")
    except CommerceError as e:
        raise _http_err(e)


@router.delete("/cart", response_model=CartOut)
def clear_cart_route(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return clear_cart(db, user)


@router.post("/orders/preview", response_model=OrderPreviewOut)
def preview_order_route(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        return create_order_preview(db, user, channel="api")
    except CommerceError as e:
        raise _http_err(e)


@router.post("/orders", response_model=OrderOut)
def place_order_route(
    payload: PlaceOrderRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return place_order_with_confirmation(
            db,
            user,
            payload.confirmation_id,
            confirm_high_value=payload.confirm_high_value,
            idempotency_key=payload.idempotency_key,
            channel="api",
        )
    except CommerceError as e:
        raise _http_err(e)


@router.get("/orders", response_model=list[OrderOut])
def list_orders_route(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list_user_orders(db, user)


@router.get("/orders/{order_id}", response_model=OrderOut)
def get_order_route(order_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        return get_user_order(db, user, order_id, channel="api")
    except CommerceError as e:
        raise _http_err(e)


@router.post("/orders/{order_id}/cancel", response_model=OrderOut)
def cancel_order_route(
    order_id: str,
    payload: CancelOrderRequest = CancelOrderRequest(),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return cancel_user_order(db, user, order_id, reason=payload.reason, channel="api")
    except CommerceError as e:
        raise _http_err(e)
