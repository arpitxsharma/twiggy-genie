from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.models import (
    CartItem,
    Dish,
    Order,
    OrderConfirmation,
    OrderEvent,
    Restaurant,
    User,
    utcnow,
)
from app.schemas import OrderEventOut, OrderOut
from app.security import new_id
from app.services.allergens import check_allergen_compatibility, check_diet_compatibility
from app.services.commerce import (
    CommerceError,
    build_cart_out,
    compute_cart_hash,
    get_or_create_cart,
    log_audit,
)

logger = logging.getLogger("twiggy.orders")

ORDER_FLOW = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
CANCELLABLE_STATES = {"PLACED", "ACCEPTED"}

TRANSITION_NOTES = {
    "ACCEPTED": "Restaurant accepted your order and queued preparation.",
    "PREPARING": "Kitchen is actively preparing your dishes.",
    "OUT_FOR_DELIVERY": "Delivery partner picked up your order and is on the way.",
    "DELIVERED": "Order delivered. Enjoy your meal!",
}


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def serialize_order(db: Session, order: Order) -> OrderOut:
    events = (
        db.query(OrderEvent)
        .filter(OrderEvent.order_id == order.id)
        .order_by(OrderEvent.created_at.asc())
        .all()
    )
    return OrderOut(
        order_id=order.id,
        user_id=order.user_id,
        confirmation_id=order.confirmation_id,
        restaurant_id=order.restaurant_id,
        restaurant_name=order.restaurant_name,
        status=order.status,
        items=list(order.items or []),
        subtotal=order.subtotal,
        delivery_fee=order.delivery_fee,
        taxes=order.taxes,
        total_amount=order.total_amount,
        estimated_eta_minutes=order.estimated_eta_minutes,
        eta_source=order.eta_source,
        delivery_address=order.delivery_address,
        high_value_acknowledged=order.high_value_acknowledged,
        can_cancel=order.status in CANCELLABLE_STATES,
        cancelled_reason=order.cancelled_reason,
        created_at=order.created_at,
        updated_at=order.updated_at,
        events=[OrderEventOut(status=e.status, note=e.note, created_at=e.created_at) for e in events],
    )


def place_order_with_confirmation(
    db: Session,
    user: User,
    confirmation_id: str,
    *,
    confirm_high_value: bool = False,
    idempotency_key: str | None = None,
    channel: str = "api",
) -> OrderOut:
    if not confirmation_id or not confirmation_id.strip():
        raise CommerceError(
            "CONFIRMATION_REQUIRED",
            "A valid confirmation_id from preview_order is required before placing an order.",
            status_code=400,
        )
    cid = confirmation_id.strip()

    # Check idempotency key first (safe duplicate retry returns existing user's order)
    if idempotency_key:
        existing_idem = db.query(Order).filter(Order.idempotency_key == idempotency_key).first()
        if existing_idem:
            if existing_idem.user_id != user.id:
                raise CommerceError("UNAUTHORIZED", "Idempotency key belongs to another user.", status_code=403)
            return serialize_order(db, existing_idem)

    conf = db.query(OrderConfirmation).filter(OrderConfirmation.id == cid).first()
    if not conf:
        log_audit(db, user_id=user.id, channel=channel, action="place_order", status="blocked",
                  detail={"reason": "confirmation_not_found", "confirmation_id": cid})
        raise CommerceError("INVALID_CONFIRMATION", "Confirmation ID not found.", status_code=404)

    # Bound to authenticated user
    if conf.user_id != user.id:
        log_audit(db, user_id=user.id, channel=channel, action="place_order", status="blocked",
                  detail={"reason": "cross_user_confirmation", "confirmation_id": cid})
        raise CommerceError("FORBIDDEN", "This confirmation ID does not belong to your account.", status_code=403)

    # One-time usage check
    if conf.used_at is not None:
        log_audit(db, user_id=user.id, channel=channel, action="place_order", status="blocked",
                  detail={"reason": "confirmation_already_used", "confirmation_id": cid})
        raise CommerceError("CONFIRMATION_ALREADY_USED", "This confirmation ID has already been used.", status_code=409)

    # Invalidated by cart modification check
    if conf.invalidated_at is not None:
        log_audit(db, user_id=user.id, channel=channel, action="place_order", status="blocked",
                  detail={"reason": "confirmation_invalidated", "confirmation_id": cid})
        raise CommerceError(
            "CONFIRMATION_INVALIDATED",
            "This confirmation ID was invalidated because the cart changed. Call preview_order again.",
            status_code=409,
        )

    # Expiry check
    if _as_utc(conf.expires_at) <= utcnow():
        log_audit(db, user_id=user.id, channel=channel, action="place_order", status="blocked",
                  detail={"reason": "confirmation_expired", "confirmation_id": cid})
        raise CommerceError(
            "CONFIRMATION_EXPIRED",
            "This confirmation ID has expired. Call preview_order to generate a fresh preview.",
            status_code=400,
        )

    # Check cart version & hash integrity
    cart = get_or_create_cart(db, user)
    cart_out = build_cart_out(db, user)
    if not cart_out.items:
        raise CommerceError("EMPTY_CART", "Cart is empty.", status_code=400)

    if cart.version != conf.cart_version:
        raise CommerceError(
            "CART_MODIFIED",
            "Cart was modified after preview. Please run preview_order again.",
            status_code=409,
        )

    current_hash = compute_cart_hash([i.model_dump() for i in cart_out.items], cart_out.total_amount, user.address)
    if current_hash != conf.cart_hash or cart_out.total_amount != conf.total_amount:
        raise CommerceError(
            "PRICE_OR_CART_CHANGED",
            "Prices, items, or delivery address changed after preview. Please run preview_order again.",
            status_code=409,
        )

    # High-value (> ₹2,000) double-confirmation check
    if conf.requires_high_value_ack and not confirm_high_value:
        log_audit(db, user_id=user.id, channel=channel, action="place_order", status="blocked",
                  detail={"reason": "high_value_unconfirmed", "total_amount": conf.total_amount})
        raise CommerceError(
            "HIGH_VALUE_CONFIRMATION_REQUIRED",
            (
                f"Order total ₹{conf.total_amount} exceeds ₹{settings.high_value_threshold_inr}. "
                "Please explicitly confirm this high-value order with confirm_high_value=true."
            ),
            status_code=400,
            detail={"total_amount": conf.total_amount, "threshold": settings.high_value_threshold_inr},
        )

    # Fresh backend revalidation of restaurant open status, diet, and allergens
    rest = db.query(Restaurant).filter(Restaurant.id == cart_out.restaurant_id).first()
    if not rest or not rest.is_open:
        raise CommerceError("RESTAURANT_CLOSED", f"{cart_out.restaurant_name} is closed and cannot accept orders.", status_code=400)

    for ci in cart_out.items:
        dish = db.query(Dish).filter(Dish.id == ci.dish_id).first()
        if not dish:
            raise CommerceError("DISH_NOT_FOUND", f"Dish {ci.dish_id} is unavailable.", status_code=404)
        ok, reason = check_diet_compatibility(user.diet, dish.veg_type, dish.jain_friendly)
        if not ok:
            raise CommerceError("DIET_VIOLATION", f"Final check blocked {dish.name}: {reason}", status_code=400)
        a_checks = check_allergen_compatibility(list(user.allergens or []), dish.allergens)
        failed = [a["allergen"] for a in a_checks if a["status"] == "FAILED"]
        if failed:
            raise CommerceError("ALLERGEN_VIOLATION", f"Final check blocked {dish.name}: contains {', '.join(failed)}.", status_code=400)

    # Atomic single-use claim + order creation
    now = utcnow()
    updated = (
        db.query(OrderConfirmation)
        .filter(OrderConfirmation.id == cid, OrderConfirmation.used_at.is_(None))
        .update({"used_at": now})
    )
    if updated != 1:
        db.rollback()
        raise CommerceError("CONFIRMATION_ALREADY_USED", "This confirmation ID was already consumed.", status_code=409)

    order_id = f"ORD-{new_id()[:10].upper()}"
    order = Order(
        id=order_id,
        user_id=user.id,
        confirmation_id=cid,
        idempotency_key=idempotency_key,
        restaurant_id=rest.id,
        restaurant_name=rest.name,
        status="PLACED",
        items=conf.items_snapshot,
        subtotal=conf.subtotal,
        delivery_fee=conf.delivery_fee,
        taxes=conf.taxes,
        total_amount=conf.total_amount,
        estimated_eta_minutes=conf.estimated_eta_minutes,
        eta_source=cart_out.eta_source,
        delivery_address=conf.delivery_address,
        high_value_acknowledged=bool(conf.requires_high_value_ack and confirm_high_value),
        next_transition_at=now + timedelta(seconds=settings.order_step_seconds),
    )
    db.add(order)
    db.add(
        OrderEvent(
            id=new_id(),
            order_id=order_id,
            status="PLACED",
            note="Order placed with verified human confirmation.",
        )
    )

    # Clear cart and bump version
    db.query(CartItem).filter(CartItem.cart_id == cart.id).delete()
    cart.version += 1
    db.commit()
    db.refresh(order)

    log_audit(
        db, user_id=user.id, channel=channel, action="place_order", status="ok",
        detail={"order_id": order_id, "total_amount": order.total_amount, "restaurant_id": rest.id},
    )
    return serialize_order(db, order)


def list_user_orders(db: Session, user: User) -> list[OrderOut]:
    advance_due_orders(db)
    rows = db.query(Order).filter(Order.user_id == user.id).order_by(Order.created_at.desc()).all()
    return [serialize_order(db, o) for o in rows]


def get_user_order(db: Session, user: User, order_id: str, *, channel: str = "api") -> OrderOut:
    advance_due_orders(db)
    oid = order_id.strip()
    order = db.query(Order).filter(Order.id == oid).first()
    if not order:
        raise CommerceError("ORDER_NOT_FOUND", f"Order '{oid}' not found.", status_code=404)
    if order.user_id != user.id:
        log_audit(db, user_id=user.id, channel=channel, action="track_order", status="blocked",
                  detail={"reason": "cross_user_access", "order_id": oid})
        raise CommerceError("FORBIDDEN", "You do not have access to this order.", status_code=403)
    return serialize_order(db, order)


def cancel_user_order(
    db: Session,
    user: User,
    order_id: str,
    reason: str = "Cancelled by user",
    *,
    channel: str = "api",
) -> OrderOut:
    advance_due_orders(db)
    oid = order_id.strip()
    order = db.query(Order).filter(Order.id == oid).first()
    if not order:
        raise CommerceError("ORDER_NOT_FOUND", f"Order '{oid}' not found.", status_code=404)
    if order.user_id != user.id:
        log_audit(db, user_id=user.id, channel=channel, action="cancel_order", status="blocked",
                  detail={"reason": "cross_user_cancel", "order_id": oid})
        raise CommerceError("FORBIDDEN", "You do not have permission to cancel this order.", status_code=403)

    if order.status == "CANCELLED":
        return serialize_order(db, order)

    if order.status not in CANCELLABLE_STATES:
        raise CommerceError(
            "CANNOT_CANCEL",
            f"Order cannot be cancelled while in status '{order.status}'. Cancellation is only allowed in PLACED or ACCEPTED states.",
            status_code=409,
        )

    order.status = "CANCELLED"
    order.cancelled_reason = reason[:255]
    order.next_transition_at = None
    db.add(
        OrderEvent(
            id=new_id(),
            order_id=order.id,
            status="CANCELLED",
            note=f"Order cancelled: {reason[:200]}",
        )
    )
    db.commit()
    db.refresh(order)

    log_audit(db, user_id=user.id, channel=channel, action="cancel_order", status="ok",
              detail={"order_id": order.id, "reason": reason})
    return serialize_order(db, order)


def advance_due_orders(db: Session) -> int:
    """Advance any active simulated orders whose next_transition_at has passed."""
    now = utcnow()
    due = (
        db.query(Order)
        .filter(
            Order.status.in_(ORDER_FLOW[:-1]),
            Order.next_transition_at.is_not(None),
            Order.next_transition_at <= now,
        )
        .all()
    )
    advanced = 0
    for order in due:
        if order.status not in ORDER_FLOW:
            continue
        idx = ORDER_FLOW.index(order.status)
        if idx >= len(ORDER_FLOW) - 1:
            order.next_transition_at = None
            continue
        next_status = ORDER_FLOW[idx + 1]
        order.status = next_status
        order.next_transition_at = (
            now + timedelta(seconds=settings.order_step_seconds)
            if next_status != "DELIVERED"
            else None
        )
        db.add(
            OrderEvent(
                id=new_id(),
                order_id=order.id,
                status=next_status,
                note=TRANSITION_NOTES.get(next_status, f"Order transitioned to {next_status}."),
            )
        )
        advanced += 1
    if advanced:
        db.commit()
    return advanced


async def order_simulator_loop(stop_event: asyncio.Event) -> None:
    logger.info("Order lifecycle simulator started (step=%ss)", settings.order_step_seconds)
    while not stop_event.is_set():
        try:
            db = SessionLocal()
            try:
                count = advance_due_orders(db)
                if count:
                    logger.info("Advanced %d simulated order(s)", count)
            finally:
                db.close()
        except Exception as exc:
            logger.warning("Order simulator tick error: %s", exc)
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=3.0)
        except asyncio.TimeoutError:
            pass
    logger.info("Order lifecycle simulator stopped")
