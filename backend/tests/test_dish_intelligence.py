from __future__ import annotations

"""
Automated regression tests for Twiggy Genie's 47-dish culinary ontology,
temperature/style/negation filtering, unlisted-dish honesty, sorting,
and multi-turn context switching & refinement.
"""

import json
from pathlib import Path

from app.services.dish_ontology import DISH_ONTOLOGY, base_key, get_dish_profile


def _eval_headers(client, diet="veg", allergens=None, city="Pune", budget=500):
    resp = client.post(
        "/api/eval/token",
        json={"diet": diet, "allergens": allergens or [], "city": city, "budget": budget},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['token']}"}


def test_ontology_covers_100_percent_of_dataset_base_dishes():
    raw_path = Path(__file__).resolve().parents[2] / "data" / "raw" / "twiggy_genie_v1" / "dishes.json"
    dishes = json.loads(raw_path.read_text(encoding="utf-8"))
    dataset_bases = {base_key(d["name"]) for d in dishes}
    missing = dataset_bases - set(DISH_ONTOLOGY.keys())
    assert not missing, f"Base dishes missing from DISH_ONTOLOGY: {sorted(missing)}"


def test_hot_excludes_cold_snacks_and_desserts(client):
    h = _eval_headers(client, diet="veg", allergens=["shellfish"], city="Pune")
    r = client.post("/api/chat", json={"message": "order something hot"}, headers=h)
    assert r.status_code == 200
    data = r.json()
    recs = data["recommendations"]
    assert len(recs) >= 3
    assert "hot" in data["reply"].lower()
    for d in recs:
        prof = get_dish_profile(d["name"], d.get("restaurant_cuisine", ""))
        assert prof.temp in ("hot", "warm"), f"Cold/room dish returned for 'hot': {d['name']} ({prof.temp})"
        assert "dessert" not in prof.tags, f"Dessert returned for 'order something hot': {d['name']}"
        assert base_key(d["name"]) not in ("pani puri", "bhel puri", "rasmalai", "fruit custard")


def test_hot_vs_cold_dessert_and_refreshing(client):
    h = _eval_headers(client, diet="veg", allergens=[], city="Pune")
    hot_d = client.post("/api/chat", json={"message": "hot dessert"}, headers=h).json()
    assert hot_d["recommendations"]
    for d in hot_d["recommendations"]:
        prof = get_dish_profile(d["name"])
        assert "dessert" in prof.tags and prof.temp in ("hot", "warm")

    cold_d = client.post("/api/chat", json={"message": "cold dessert"}, headers=h).json()
    assert cold_d["recommendations"]
    for d in cold_d["recommendations"]:
        prof = get_dish_profile(d["name"])
        assert "dessert" in prof.tags and prof.temp in ("cold", "room")


def test_masala_dosa_does_not_leak_paneer_butter_masala(client):
    h = _eval_headers(client, diet="veg", allergens=[], city="Pune")
    data = client.post("/api/chat", json={"message": "masala dosa"}, headers=h).json()
    assert data["recommendations"]
    for d in data["recommendations"]:
        assert "dosa" in d["name"].lower(), f"Non-dosa dish leaked into 'masala dosa': {d['name']}"


def test_unlisted_multiword_dish_is_honest(client):
    h = _eval_headers(client, diet="veg", allergens=[], city="Pune")
    for q in ("paneer tikka", "french fries", "pizza", "momos"):
        data = client.post("/api/chat", json={"message": q}, headers=h).json()
        low = data["reply"].lower()
        assert "don’t see" in low or "don't see" in low, f"Did not disclose unlisted dish '{q}': {data['reply'][:140]}"
        assert len(data["recommendations"]) > 0


def test_negations_never_contradict_or_leak(client):
    h = _eval_headers(client, diet="veg", allergens=["shellfish"], city="Pune")
    nf = client.post("/api/chat", json={"message": "no fried, no potato"}, headers=h).json()
    assert nf["recommendations"]
    for d in nf["recommendations"]:
        tags = get_dish_profile(d["name"]).tags
        assert "fried" not in tags, f"Fried dish leaked into 'no fried, no potato': {d['name']}"
        assert "potato" not in tags, f"Potato dish leaked into 'no fried, no potato': {d['name']}"

    nr = client.post("/api/chat", json={"message": "no rice, something filling"}, headers=h).json()
    assert nr["recommendations"]
    for d in nr["recommendations"]:
        tags = get_dish_profile(d["name"]).tags
        assert "rice" not in tags, f"Rice dish leaked into 'no rice': {d['name']}"
        assert "filling" in tags


def test_cheapest_meal_excludes_desserts_and_fastest_sorts_eta(client):
    h = _eval_headers(client, diet="veg", allergens=[], city="Pune")
    cheap = client.post("/api/chat", json={"message": "cheapest veg meal"}, headers=h).json()
    recs = cheap["recommendations"]
    assert len(recs) >= 3
    for d in recs:
        assert "dessert" not in get_dish_profile(d["name"]).tags
    prices = [d["price"] for d in recs]
    assert prices == sorted(prices), f"Prices not ascending for 'cheapest': {prices}"

    fast = client.post("/api/chat", json={"message": "fastest food near me"}, headers=h).json()
    etas = [d["eta_minutes"] for d in fast["recommendations"]]
    assert etas == sorted(etas), f"ETAs not ascending for 'fastest': {etas}"


def test_no_onion_garlic_enforces_jain(client):
    h = _eval_headers(client, diet="veg", allergens=[], city="Pune")
    data = client.post("/api/chat", json={"message": "no onion garlic"}, headers=h).json()
    assert data["recommendations"]
    for d in data["recommendations"]:
        assert d["jain_friendly"] is True


def test_multiturn_switch_spicier_cheaper_and_negation(client):
    h = _eval_headers(client, diet="veg", allergens=["shellfish"], city="Pune")
    t1 = client.post("/api/chat", json={"message": "order something hot"}, headers=h).json()
    cid = t1["conversation_id"]
    max_sp_1 = max(d["spice_level"] for d in t1["recommendations"])

    # "make it spicier" MUST raise minimum spice above Turn 1's shown top dishes
    t2 = client.post("/api/chat", json={"message": "make it spicier", "conversation_id": cid}, headers=h).json()
    assert t2["recommendations"]
    assert min(d["spice_level"] for d in t2["recommendations"]) >= min(5, max_sp_1 + 1)

    # Switching to "cold dessert" clears stale hot/spicy filters!
    t3 = client.post("/api/chat", json={"message": "actually give me a cold dessert", "conversation_id": cid}, headers=h).json()
    assert t3["recommendations"]
    for d in t3["recommendations"]:
        prof = get_dish_profile(d["name"])
        assert "dessert" in prof.tags and prof.temp in ("cold", "room")

    # Rejecting returns fresh options
    ids_3 = {d["dish_id"] for d in t3["recommendations"]}
    t4 = client.post("/api/chat", json={"message": "different options", "conversation_id": cid}, headers=h).json()
    assert t4["recommendations"]
    assert ids_3.isdisjoint({d["dish_id"] for d in t4["recommendations"]})

    # Crispy -> no fried preserves no-fried rule strictly
    client.post("/api/chat", json={"message": "something crispy", "conversation_id": cid}, headers=h)
    t6 = client.post("/api/chat", json={"message": "no fried", "conversation_id": cid}, headers=h).json()
    for d in t6["recommendations"]:
        assert "fried" not in get_dish_profile(d["name"]).tags


def test_small_talk_and_off_topic_never_dump_365_dishes(client):
    h = _eval_headers(client, diet="veg", allergens=["shellfish"], city="Pune")
    for msg in (
        "how are you",
        "what's up",
        "who are you",
        "what can you do",
        "thanks",
        "ok",
        "tell me a joke",
        "my profile",
        "what is the capital of france",
    ):
        data = client.post("/api/chat", json={"message": msg}, headers=h).json()
        assert data["recommendations"] == [], f"Unexpected dish dump for '{msg}': {data['recommendations']}"
        assert data["tool_calls"] == [], f"Should not search restaurants for '{msg}': {data['tool_calls']}"
        assert "365 verified" not in data["reply"]
        assert len(data["reply"]) > 10


def test_price_ranges_and_honest_out_of_range_response(client):
    # Exact range in Pune (veg spicy ₹200–₹300)
    h_pune = _eval_headers(client, diet="veg", allergens=["shellfish"], city="Pune")
    in_r = client.post("/api/chat", json={"message": "something spicy 200-300 range"}, headers=h_pune).json()
    assert in_r["recommendations"]
    for d in in_r["recommendations"]:
        assert 200 <= d["price"] <= 300, f"Out-of-range dish returned for 200-300: {d['name']} ₹{d['price']}"
        assert d["spice_level"] >= 3

    # Out-of-range en-dash query from user screenshot ("something spicy 500–1000 range")
    out_r = client.post("/api/chat", json={"message": "something spicy 500–1000 range"}, headers=h_pune).json()
    low = out_r["reply"].lower()
    assert "no single" in low and "₹500–₹1000" in out_r["reply"]
    assert "highest-priced single dish" in low
    # Must show HIGHEST-priced spicy picks (never ₹114 Pav Bhaji at top!)
    prices = [d["price"] for d in out_r["recommendations"]]
    assert prices[0] >= 300, f"Expected highest-priced spicy pick first, got {prices}"
    assert prices == sorted(prices, reverse=True)

    # Actual ₹500–₹700 single dishes exist in Mumbai nonveg
    h_mum = _eval_headers(client, diet="nonveg", allergens=[], city="Mumbai")
    mum_r = client.post("/api/chat", json={"message": "between 500 and 700"}, headers=h_mum).json()
    assert mum_r["recommendations"]
    for d in mum_r["recommendations"]:
        assert 500 <= d["price"] <= 700, f"Out-of-range Mumbai dish: {d['name']} ₹{d['price']}"
