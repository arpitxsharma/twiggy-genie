from __future__ import annotations

import json
from pathlib import Path

from app.database import SessionLocal
from app.models import Dish, Restaurant
from app.services.mcp_tools import MCP_TOOL_NAMES


def test_health_endpoint(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["restaurants"] == 120
    assert body["dishes"] == 3000


def test_auth_signup_login_profile_flow(client):
    signup = client.post(
        "/api/auth/signup",
        json={
            "email": "judge-test@example.com",
            "password": "StrongPassword123",
            "name": "Judge Tester",
            "diet": "jain",
            "allergens": ["peanuts"],
            "city": "Pune",
            "address": "Koregaon Park, Pune",
            "budget": 450,
            "spice_preference": 2,
        },
    )
    assert signup.status_code == 201, signup.text
    token = signup.json()["token"]
    h = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/auth/me", headers=h)
    assert me.status_code == 200
    assert me.json()["diet"] == "jain"
    assert me.json()["allergens"] == ["peanut"]

    upd = client.put("/api/auth/me", json={"budget": 700, "city": "Mumbai"}, headers=h)
    assert upd.status_code == 200
    assert upd.json()["budget"] == 700
    assert upd.json()["city"] == "Mumbai"

    login = client.post("/api/auth/login", json={"email": "judge-test@example.com", "password": "StrongPassword123"})
    assert login.status_code == 200


def test_mcp_endpoint_auth_and_protocol(client):
    # Unauthenticated /mcp must fail with 401
    init_body = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "pytest-mcp", "version": "1.0"},
        },
    }
    unauth = client.post("/mcp", json=init_body, headers={"Accept": "application/json, text/event-stream"})
    assert unauth.status_code == 401

    # Authenticated eval token -> initialize & list_tools
    tok = client.post("/api/eval/token", json={"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}).json()["token"]
    headers = {
        "Authorization": f"Bearer {tok}",
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }

    init_resp = client.post("/mcp", json=init_body, headers=headers)
    assert init_resp.status_code == 200, f"MCP init failed: {init_resp.status_code} {init_resp.text}"

    list_body = {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
    list_resp = client.post("/mcp", json=list_body, headers=headers)
    assert list_resp.status_code == 200, list_resp.text

    raw_text = list_resp.text
    if "data:" in raw_text:
        for line in raw_text.splitlines():
            if line.startswith("data:"):
                raw_text = line[5:].strip()
                break
    parsed = json.loads(raw_text)
    tool_names = [t["name"] for t in parsed["result"]["tools"]]
    for required in MCP_TOOL_NAMES:
        assert required in tool_names, f"Missing MCP tool {required}; got {tool_names}"

    # Call get_menu on R001 (from dataset README example)
    call_body = {
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {"name": "get_menu", "arguments": {"restaurant_id": "R001"}},
    }
    call_resp = client.post("/mcp", json=call_body, headers=headers)
    assert call_resp.status_code == 200, call_resp.text
    assert "R001" in call_resp.text


def test_chat_multi_turn_and_human_confirmation(client):
    tok = client.post("/api/eval/token", json={"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}).json()["token"]
    h = {"Authorization": f"Bearer {tok}"}

    t1 = client.post("/api/chat", json={"message": "something spicy under 300 in 30 minutes, no peanuts, I am vegetarian"}, headers=h)
    assert t1.status_code == 200
    d1 = t1.json()
    assert any(tc["tool"] == "search_restaurants" for tc in d1["tool_calls"])
    assert len(d1["recommendations"]) > 0
    for rec in d1["recommendations"]:
        assert rec["veg_type"] == "veg"
        assert "peanut" not in rec["allergens"]
        assert rec["price"] <= 300

    conv_id = d1["conversation_id"]
    t2 = client.post("/api/chat", json={"message": "make it less spicy", "conversation_id": conv_id}, headers=h)
    assert t2.status_code == 200
    d2 = t2.json()
    assert all(rec["spice_level"] <= 2 for rec in d2["recommendations"])

    # Ambiguous request asks clarifying question
    t3 = client.post("/api/chat", json={"message": "something nice"}, headers=h)
    assert t3.status_code == 200
    assert t3.json()["clarifying_question"] is not None


def test_hinglish_ordering_and_budget_warning(client):
    tok = client.post("/api/eval/token", json={"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 300}).json()["token"]
    h = {"Authorization": f"Bearer {tok}"}

    # Hinglish search bonus
    r = client.post("/api/chat", json={"message": "kuch teekha veg 300 ke andar, 30 min mein, peanut mat daalna"}, headers=h)
    assert r.status_code == 200
    recs = r.json()["recommendations"]
    assert len(recs) > 0
    for rec in recs:
        assert rec["veg_type"] == "veg"
        assert "peanut" not in rec["allergens"]
        assert rec["price"] <= 300
        assert rec["spice_level"] >= 3

    # Profile budget warning on preview_order (D0001 price 343 + delivery/tax > 300)
    add = client.post("/api/cart/items", json={"dish_id": "D0001", "quantity": 1}, headers=h)
    assert add.status_code == 200
    assert add.json()["exceeds_user_budget"] is True
    assert add.json()["budget_warning"] is not None
    prev = client.post("/api/orders/preview", headers=h)
    assert prev.status_code == 200
    assert prev.json()["exceeds_user_budget"] is True
    assert prev.json()["budget_warning"] is not None

    # Multi-turn remove one
    rm = client.post("/api/chat", json={"message": "ek hata do"}, headers=h)
    assert rm.status_code == 200
    assert rm.json()["cart"]["item_count"] == 0
