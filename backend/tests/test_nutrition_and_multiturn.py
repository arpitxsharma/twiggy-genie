from __future__ import annotations

"""
Automated tests for nutritional intelligence, relevance-first ranking,
honest uncertainty reporting, multi-turn memory, and user feedback refinement.
"""

from app.services.nutrition import (
    NUTRITION_METADATA_AVAILABLE,
    base_dish_name,
    estimate_dish_nutrition,
    evaluate_nutrition_goal,
)

SWEET_OR_STREET_TRAPS = {
    "pav bhaji",
    "dabeli",
    "pani puri",
    "bhel puri",
    "vada pav",
    "gulab jamun",
    "rasmalai",
    "fruit custard",
    "chocolate brownie",
    "peanut chikki",
}


def _eval_headers(client, diet="veg", allergens=None, city="Pune", budget=500):
    resp = client.post(
        "/api/eval/token",
        json={"diet": diet, "allergens": allergens or [], "city": city, "budget": budget},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['token']}"}


def test_nutrition_metadata_honesty():
    assert NUTRITION_METADATA_AVAILABLE is False
    est = estimate_dish_nutrition("Paneer Tikka Salad", "Healthy")
    assert est["has_verified_nutrition"] is False
    # Never returns VERIFIED when dataset lacks macro columns
    st, reason, pts = evaluate_nutrition_goal("high_protein", est)
    assert st == "UNKNOWN"
    assert pts > 0
    assert "not verified" in reason.lower()

    st_s, _, _ = evaluate_nutrition_goal("zero_sugar", est)
    assert st_s == "UNKNOWN"

    dessert = estimate_dish_nutrition("Gulab Jamun", "Desserts")
    st_d, _, _ = evaluate_nutrition_goal("zero_sugar", dessert)
    assert st_d == "FAILED"


def test_zero_sugar_high_protein_pune_veg_excludes_street_food_and_desserts(client):
    h = _eval_headers(client, diet="veg", allergens=["shellfish"], city="Pune")
    r = client.post("/api/chat", json={"message": "hey suugest me zero sugar+high protein rich"}, headers=h)
    assert r.status_code == 200
    data = r.json()
    recs = data["recommendations"]
    reply_low = data["reply"].lower()

    assert len(recs) > 0
    # Must explicitly disclose missing nutrition metadata & NEVER claim macro-verified
    assert "cannot verify" in reply_low or "don’t have exact nutrition" in reply_low or "don't have exact nutrition" in reply_low
    assert "verified option(s)" not in reply_low

    # Must NEVER recommend Pav Bhaji, Dabeli, Pani Puri, or Desserts!
    for rec in recs:
        b = base_dish_name(rec["name"])
        assert b not in SWEET_OR_STREET_TRAPS, f"Inappropriate dish returned for zero-sugar high-protein: {rec['name']}"
        assert rec["veg_type"] == "veg"
        assert "shellfish" not in rec["allergens"]
        # Nutritional constraint checks must NEVER be VERIFIED
        for ch in rec["constraints"]:
            if ch["name"] in ("Zero sugar", "High protein"):
                assert ch["status"] == "UNKNOWN", f"False VERIFIED nutritional claim on {ch}"


def test_high_protein_veg_under_300(client):
    h = _eval_headers(client, diet="veg", allergens=[], city="Bengaluru")
    r = client.post("/api/chat", json={"message": "high protein vegetarian food under 300"}, headers=h)
    assert r.status_code == 200
    recs = r.json()["recommendations"]
    assert len(recs) > 0
    for rec in recs:
        assert rec["veg_type"] == "veg"
        assert rec["price"] <= 300
        assert rec["nutrition"]["protein_tier"] in ("high_indicator", "moderate_indicator")


def test_low_sugar_high_protein_nonveg(client):
    h = _eval_headers(client, diet="nonveg", allergens=["peanut"], city="Bengaluru")
    r = client.post("/api/chat", json={"message": "low sugar and high protein"}, headers=h)
    assert r.status_code == 200
    recs = r.json()["recommendations"]
    assert len(recs) > 0
    for rec in recs:
        assert "peanut" not in rec["allergens"]
        assert base_dish_name(rec["name"]) not in SWEET_OR_STREET_TRAPS
        assert rec["nutrition"]["protein_tier"] in ("high_indicator", "moderate_indicator")


def test_multi_turn_refinement_and_zero_sugar_preserved(client):
    h = _eval_headers(client, diet="veg", allergens=["shellfish"], city="Pune")
    t1 = client.post("/api/chat", json={"message": "hey suugest me zero sugar+high protein rich"}, headers=h).json()
    conv_id = t1["conversation_id"]
    first_ids = {d["dish_id"] for d in t1["recommendations"][:4]}
    assert len(first_ids) > 0

    # Follow-up reinforcing protein MUST preserve zero_sugar and acknowledge refinement
    t2 = client.post("/api/chat", json={"message": "i want protein rich", "conversation_id": conv_id}, headers=h).json()
    assert "zero-sugar" in t2["reply"].lower()
    for rec in t2["recommendations"]:
        assert base_dish_name(rec["name"]) not in SWEET_OR_STREET_TRAPS
        assert any(c["name"] == "Zero sugar" for c in rec["constraints"])


def test_user_rejection_returns_fresh_non_repeating_options(client):
    h = _eval_headers(client, diet="veg", allergens=[], city="Pune")
    t1 = client.post("/api/chat", json={"message": "zero sugar high protein"}, headers=h).json()
    conv_id = t1["conversation_id"]
    ids_1 = {d["dish_id"] for d in t1["recommendations"][:4]}
    assert len(ids_1) >= 2

    t2 = client.post("/api/chat", json={"message": "i don't like these, find something better", "conversation_id": conv_id}, headers=h).json()
    ids_2 = {d["dish_id"] for d in t2["recommendations"][:4]}
    assert len(ids_2) > 0
    assert ids_1.isdisjoint(ids_2), f"Repeated rejected dishes! first={ids_1}, second={ids_2}"
    assert "skipped" in t2["reply"].lower() or "different" in t2["reply"].lower() or "fresh" in t2["reply"].lower()


def test_cheaper_options_followup_preserves_nutrition_goals(client):
    h = _eval_headers(client, diet="veg", allergens=[], city="Bengaluru")
    t1 = client.post("/api/chat", json={"message": "high protein food"}, headers=h).json()
    conv_id = t1["conversation_id"]
    avg_1 = sum(d["price"] for d in t1["recommendations"][:4]) / min(4, len(t1["recommendations"]))

    t2 = client.post("/api/chat", json={"message": "show cheaper options", "conversation_id": conv_id}, headers=h).json()
    recs_2 = t2["recommendations"][:4]
    assert len(recs_2) > 0
    avg_2 = sum(d["price"] for d in recs_2) / len(recs_2)
    assert avg_2 <= avg_1
    for rec in recs_2:
        assert rec["nutrition"]["protein_tier"] in ("high_indicator", "moderate_indicator")


def test_no_matching_nutritional_data_jain_dairy_allergy(client):
    # Jain + dairy allergy in Pune leaves 0 high-protein dairy-free Jain dishes
    h = _eval_headers(client, diet="jain", allergens=["dairy"], city="Pune")
    r = client.post("/api/chat", json={"message": "zero sugar high protein"}, headers=h)
    assert r.status_code == 200
    data = r.json()
    reply_low = data["reply"].lower()
    # Must NOT return Paneer (dairy) or desserts/street snacks as verified matches
    for rec in data["recommendations"]:
        assert "dairy" not in rec["allergens"]
        assert rec["jain_friendly"] is True
        assert base_dish_name(rec["name"]) not in SWEET_OR_STREET_TRAPS
    if not data["recommendations"]:
        assert "couldn’t find" in reply_low or "couldn't find" in reply_low or "could not find" in reply_low


def test_change_only_one_constraint_spice(client):
    h = _eval_headers(client, diet="veg", allergens=["peanut"], city="Bengaluru")
    t1 = client.post("/api/chat", json={"message": "high protein zero sugar under 350"}, headers=h).json()
    conv_id = t1["conversation_id"]
    t2 = client.post("/api/chat", json={"message": "make it less spicy", "conversation_id": conv_id}, headers=h).json()
    for rec in t2["recommendations"]:
        assert rec["spice_level"] <= 2
        assert rec["price"] <= 350
        assert rec["veg_type"] == "veg"
        assert "peanut" not in rec["allergens"]
        assert base_dish_name(rec["name"]) not in SWEET_OR_STREET_TRAPS


def test_cravings_unlisted_dishes_and_varied_replies(client):
    h = _eval_headers(client, diet="veg", allergens=[], city="Bengaluru")

    # 1. "something crispy" must return real crispy dishes, NOT a clarifying loop
    crispy = client.post("/api/chat", json={"message": "something crispy"}, headers=h).json()
    assert crispy["clarifying_question"] is None
    assert len(crispy["recommendations"]) >= 2
    assert "crispy" in crispy["reply"].lower()

    # 2. "french fries" must honestly note it's not on the menu & offer crispy picks
    fries = client.post("/api/chat", json={"message": "french fries"}, headers=h).json()
    assert fries["clarifying_question"] is None
    assert "french fries" in fries["reply"].lower()
    assert "don’t see" in fries["reply"].lower() or "don't see" in fries["reply"].lower()
    assert len(fries["recommendations"]) >= 2

    # 3. "something chalant" must respond warmly with real picks, NOT repeat the generic question
    chalant = client.post("/api/chat", json={"message": "something chalant"}, headers=h).json()
    assert chalant["clarifying_question"] is None
    assert len(chalant["recommendations"]) >= 2

    # 4. Repeated vague prompts must vary phrasing instead of repeating identically
    v1 = client.post("/api/chat", json={"message": "hi"}, headers=h).json()
    conv = v1["conversation_id"]
    v2 = client.post("/api/chat", json={"message": "idk", "conversation_id": conv}, headers=h).json()
    assert v1["reply"] != v2["reply"]


def test_diverse_base_dishes_in_nutrition_recommendations(client):
    h = _eval_headers(client, diet="veg", allergens=[], city="Pune")
    r = client.post("/api/chat", json={"message": "zero sugar high protein"}, headers=h).json()
    bases = [base_dish_name(d["name"]) for d in r["recommendations"][:4]]
    assert len(set(bases)) >= 2, f"Expected varied base dishes, got: {bases}"
