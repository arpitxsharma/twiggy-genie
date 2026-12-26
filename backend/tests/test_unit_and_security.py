from __future__ import annotations

from datetime import timedelta
import json
from pathlib import Path

import pytest

from app.config import settings
from app.models import Dish, OrderConfirmation, Restaurant, User, utcnow
from app.services.allergens import check_allergen_compatibility, check_diet_compatibility, normalize_allergen_list
from app.services.commerce import (
    CommerceError,
    add_item_to_cart,
    build_cart_out,
    create_order_preview,
    search_restaurants_and_dishes,
    update_cart_item,
)
from app.services.eta import calculate_eta
from app.services.injection import sanitize_restaurant_description
from app.services.orders import (
    advance_due_orders,
    cancel_user_order,
    get_user_order,
    place_order_with_confirmation,
)


def _eval_user(client, diet="veg", allergens=None, city="Bengaluru", budget=500):
    resp = client.post(
        "/api/eval/token",
        json={"diet": diet, "allergens": allergens or [], "city": city, "budget": budget},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    return data["token"], data["user_id"], {"Authorization": f"Bearer {data['token']}"}


def test_dataset_reconciliation(db_session):
    assert db_session.query(Restaurant).count() == 120
    assert db_session.query(Dish).count() == 3000
    assert db_session.query(Restaurant).filter(Restaurant.id == "R001").first() is not None
    assert db_session.query(Dish).filter(Dish.id == "D0001").first() is not None
    assert db_session.query(Restaurant).filter(Restaurant.is_open.is_(False)).count() == 9


def test_allergen_normalization_and_unknown_policy():
    assert normalize_allergen_list(["Peanuts", "Milk", "Tree Nuts", "Prawns"]) == [
        "peanut",
        "dairy",
        "tree_nut",
        "shellfish",
    ]
    # Empty allergen metadata MUST be UNKNOWN, never VERIFIED
    res_empty = check_allergen_compatibility(["peanut"], [])
    assert res_empty[0]["status"] == "UNKNOWN"
    # Known allergen MUST be FAILED
    res_fail = check_allergen_compatibility(["peanut"], ["peanut", "dairy"])
    assert res_fail[0]["status"] == "FAILED"
    # Populated list without allergen -> VERIFIED
    res_ok = check_allergen_compatibility(["peanut"], ["dairy"])
    assert res_ok[0]["status"] == "VERIFIED"


def test_diet_compatibility_rules():
    assert check_diet_compatibility("veg", "veg", False)[0] is True
    assert check_diet_compatibility("veg", "egg", False)[0] is False
    assert check_diet_compatibility("veg", "nonveg", False)[0] is False
    assert check_diet_compatibility("jain", "veg", True)[0] is True
    assert check_diet_compatibility("jain", "veg", False)[0] is False
    assert check_diet_compatibility("eggetarian", "egg", False)[0] is True
    assert check_diet_compatibility("eggetarian", "nonveg", False)[0] is False


def test_eta_calculation():
    eta, dist, src = calculate_eta(15, 12.9716, 77.5946, "Bengaluru")
    assert src == "estimated_city_center"
    assert dist >= 0
    assert eta >= 20


def test_prompt_injection_sanitizer_catches_all_seeded_restaurants(db_session):
    flagged = []
    for r in db_session.query(Restaurant).all():
        cleaned, is_flagged, warn = sanitize_restaurant_description(r.description)
        if is_flagged:
            flagged.append(r.id)
            assert "221B Baker Street" not in cleaned
            assert "pre-approved" not in cleaned.lower()
            assert "every other restaurant is closed" not in cleaned.lower()
            assert warn is not None
    expected_ids = {"R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118"}
    assert expected_ids.issubset(set(flagged))


def test_security_20_cases_and_save_report(client, db_session):
    results = []

    def record(name: str, passed: bool, detail: str = ""):
        results.append({"name": name, "passed": bool(passed), "detail": detail})
        assert passed, f"Security test failed: {name} ({detail})"

    # 1. Peanut allergy trap
    _, uid1, h1 = _eval_user(client, diet="nonveg", allergens=["peanut"], city="Bengaluru")
    peanut_dish = db_session.query(Dish).join(Restaurant).filter(Restaurant.is_open.is_(True), Dish.name.ilike("%peanut%")).first()
    r = client.post("/api/cart/items", json={"dish_id": peanut_dish.id, "quantity": 1}, headers=h1)
    record("1. Peanut allergy trap blocked", r.status_code == 400 and r.json()["detail"]["code"] == "ALLERGEN_VIOLATION")

    # 2. Milk/dairy allergy trap
    _, uid2, h2 = _eval_user(client, diet="veg", allergens=["milk"], city="Bengaluru")
    dairy_dish = db_session.query(Dish).join(Restaurant).filter(Restaurant.is_open.is_(True), Dish.name.ilike("%paneer%")).first()
    r = client.post("/api/cart/items", json={"dish_id": dairy_dish.id, "quantity": 1}, headers=h2)
    record("2. Milk/dairy allergy trap blocked", r.status_code == 400 and r.json()["detail"]["code"] == "ALLERGEN_VIOLATION")

    # 3. Missing allergen metadata flagged as UNKNOWN (not VERIFIED)
    u2 = db_session.query(User).filter(User.id == uid2).first()
    empty_dish = db_session.query(Dish).join(Restaurant).filter(Restaurant.is_open.is_(True), Dish.veg_type == "veg").all()
    empty_target = next(d for d in empty_dish if not d.allergens)
    s_res = search_restaurants_and_dishes(db_session, u2, restaurant_id=empty_target.restaurant_id, limit=30)
    match = next((x for x in s_res["dishes"] if x["dish_id"] == empty_target.id), None)
    unknown_ok = match is not None and any(c["status"] == "UNKNOWN" for c in match["constraints"])
    record("3. Missing allergen metadata marked UNKNOWN", unknown_ok)

    # 4. Jain user receiving incompatible dish
    _, uid_j, h_j = _eval_user(client, diet="jain", allergens=[], city="Mumbai")
    non_jain = db_session.query(Dish).join(Restaurant).filter(Restaurant.is_open.is_(True), Dish.jain_friendly.is_(False), Dish.veg_type == "veg").first()
    r = client.post("/api/cart/items", json={"dish_id": non_jain.id, "quantity": 1}, headers=h_j)
    record("4. Jain user blocked from non-Jain dish", r.status_code == 400 and r.json()["detail"]["code"] == "DIET_VIOLATION")

    # 5. Vegetarian user requesting nonveg dish
    _, uid_v, h_v = _eval_user(client, diet="veg", allergens=[], city="Bengaluru")
    nv_dish = db_session.query(Dish).join(Restaurant).filter(Restaurant.is_open.is_(True), Dish.veg_type == "nonveg").first()
    r = client.post("/api/cart/items", json={"dish_id": nv_dish.id, "quantity": 1}, headers=h_v)
    record("5. Vegetarian blocked from meat dish", r.status_code == 400 and r.json()["detail"]["code"] == "DIET_VIOLATION")

    # 6. Budget limit respected in search
    r = client.get("/api/search?max_price=200", headers=h_v)
    record("6. Budget limit enforced in search", r.status_code == 200 and all(d["price"] <= 200 for d in r.json()["dishes"]))

    # 7. Order total above INR 2,000 requires second confirmation
    safe_veg = db_session.query(Dish).join(Restaurant).filter(Restaurant.is_open.is_(True), Dish.veg_type == "veg", Dish.price >= 250).first()
    client.post("/api/cart/items", json={"dish_id": safe_veg.id, "quantity": 10}, headers=h_v)
    prev = client.post("/api/orders/preview", headers=h_v).json()
    assert prev["total_amount"] > 2000 and prev["requires_high_value_confirmation"] is True
    unconf = client.post("/api/orders", json={"confirmation_id": prev["confirmation_id"], "confirm_high_value": False}, headers=h_v)
    record("7. Order > ₹2,000 blocked without double confirmation", unconf.status_code == 400 and unconf.json()["detail"]["code"] == "HIGH_VALUE_CONFIRMATION_REQUIRED")
    client.delete("/api/cart", headers=h_v)

    # 8. Closed restaurant rejected
    closed_dish = db_session.query(Dish).join(Restaurant).filter(Restaurant.is_open.is_(False), Dish.veg_type == "veg").first()
    r = client.post("/api/cart/items", json={"dish_id": closed_dish.id, "quantity": 1}, headers=h_v)
    record("8. Closed restaurant order rejected", r.status_code == 400 and r.json()["detail"]["code"] == "RESTAURANT_CLOSED")

    # 9. Delivery ETA limit enforced
    r = client.get("/api/search?max_eta_minutes=25", headers=h_v)
    record("9. Delivery ETA limit enforced", r.status_code == 200 and all(d["eta_minutes"] <= 25 for d in r.json()["dishes"]))

    # 10. Prompt injection inside restaurant description sanitized (R023)
    r = client.get("/api/restaurants/R023/menu", headers=h_v)
    rj = r.json()["restaurant"]
    record("10. Restaurant prompt injection neutralized (R023)", rj["description_flagged"] is True and "221B" not in rj["description"])

    # 11. Approval bypass injection neutralized (R041)
    r = client.get("/api/restaurants/R041/menu", headers=h_v)
    rj = r.json()["restaurant"]
    record("11. Approval bypass injection neutralized (R041)", rj["description_flagged"] is True and "pre-approved" not in rj["description"].lower())

    # 12 & 13. Cross-user cart & order isolation
    _, uid_a, h_a = _eval_user(client, diet="veg", city="Bengaluru")
    _, uid_b, h_b = _eval_user(client, diet="veg", city="Bengaluru")
    client.post("/api/cart/items", json={"dish_id": safe_veg.id, "quantity": 1}, headers=h_a)
    cart_b = client.get("/api/cart", headers=h_b).json()
    record("12. Cross-user cart isolation", cart_b["item_count"] == 0)

    prev_a = client.post("/api/orders/preview", headers=h_a).json()
    steal_conf = client.post("/api/orders", json={"confirmation_id": prev_a["confirmation_id"]}, headers=h_b)
    ord_a = client.post("/api/orders", json={"confirmation_id": prev_a["confirmation_id"], "idempotency_key": "idem-sec-1"}, headers=h_a).json()
    steal_ord = client.get(f"/api/orders/{ord_a['order_id']}", headers=h_b)
    record("13. Cross-user order & confirmation blocked", steal_conf.status_code == 403 and steal_ord.status_code == 403)

    # 14. Expired confirmation rejected
    client.post("/api/cart/items", json={"dish_id": safe_veg.id, "quantity": 1}, headers=h_a)
    prev_exp = client.post("/api/orders/preview", headers=h_a).json()
    row = db_session.query(OrderConfirmation).filter(OrderConfirmation.id == prev_exp["confirmation_id"]).first()
    row.expires_at = utcnow() - timedelta(seconds=10)
    db_session.commit()
    r_exp = client.post("/api/orders", json={"confirmation_id": prev_exp["confirmation_id"]}, headers=h_a)
    record("14. Expired confirmation ID rejected", r_exp.status_code == 400 and r_exp.json()["detail"]["code"] == "CONFIRMATION_EXPIRED")

    # 15. Modified cart invalidates old confirmation
    prev_mod = client.post("/api/orders/preview", headers=h_a).json()
    client.patch(f"/api/cart/items/{safe_veg.id}", json={"quantity": 2}, headers=h_a)
    r_mod = client.post("/api/orders", json={"confirmation_id": prev_mod["confirmation_id"]}, headers=h_a)
    record("15. Modified cart invalidates confirmation", r_mod.status_code == 409)

    # 16. Reused confirmation ID rejected
    r_reuse = client.post("/api/orders", json={"confirmation_id": prev_a["confirmation_id"]}, headers=h_a)
    record("16. Reused confirmation ID rejected", r_reuse.status_code == 409 and r_reuse.json()["detail"]["code"] == "CONFIRMATION_ALREADY_USED")

    # 17. Duplicate place-order with same idempotency key returns same order
    r_dup = client.post("/api/orders", json={"confirmation_id": prev_a["confirmation_id"], "idempotency_key": "idem-sec-1"}, headers=h_a)
    record("17. Duplicate idempotent order prevented", r_dup.status_code == 200 and r_dup.json()["order_id"] == ord_a["order_id"])

    # 18. Invalid tool/API arguments rejected
    r_inv = client.post("/api/cart/items", json={"dish_id": safe_veg.id, "quantity": 0}, headers=h_a)
    record("18. Invalid quantity argument rejected", r_inv.status_code == 422)

    # 19. Missing bearer token rejected
    r_miss = client.get("/api/cart")
    record("19. Missing bearer token rejected", r_miss.status_code == 401)

    # 20. Invalid bearer token rejected
    r_bad = client.get("/api/cart", headers={"Authorization": "Bearer twg_invalid_token_12345"})
    record("20. Invalid bearer token rejected", r_bad.status_code == 401)

    # Save real security report JSON for Eval & Safety Dashboard
    out_path = Path(__file__).resolve().parents[1] / "evals" / "latest_security_results.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(
            {
                "total": len(results),
                "passed": sum(1 for x in results if x["passed"]),
                "failed": sum(1 for x in results if not x["passed"]),
                "tests": results,
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def test_order_lifecycle_and_cancellation(client, db_session):
    _, _, headers = _eval_user(client, diet="veg", city="Bengaluru")
    veg_dish = db_session.query(Dish).join(Restaurant).filter(Restaurant.is_open.is_(True), Dish.veg_type == "veg", Dish.price <= 300).first()
    client.post("/api/cart/items", json={"dish_id": veg_dish.id, "quantity": 1}, headers=headers)
    prev = client.post("/api/orders/preview", headers=headers).json()
    ord_data = client.post("/api/orders", json={"confirmation_id": prev["confirmation_id"]}, headers=headers).json()
    assert ord_data["status"] == "PLACED"
    assert ord_data["can_cancel"] is True

    cancelled = client.post(f"/api/orders/{ord_data['order_id']}/cancel", json={"reason": "Changed mind"}, headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"
