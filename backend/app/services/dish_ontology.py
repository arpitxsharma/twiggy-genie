from __future__ import annotations

"""
Factual culinary ontology covering all 47 unique base dishes in
`data/raw/twiggy_genie_v1/dishes.json`.

Used ONLY for intent relevance filtering (temperature, texture, meal type,
cooking style, occasion, negative ingredient/style exclusions) and honest
unlisted-dish fallback suggestions. Never fabricates nutritional macros
(`protein_g`, `sugar_g`, `calories`) or overrides hard diet/allergen checks.
"""

from dataclasses import dataclass
import re
from typing import Any, Literal

ServingTemp = Literal["hot", "warm", "room", "cold"]


@dataclass(frozen=True)
class DishProfile:
    temp: ServingTemp
    tags: frozenset[str]
    short_desc: str
    meal_types: frozenset[str]


# Every single base dish from data/raw/twiggy_genie_v1/dishes.json (47 total)
DISH_ONTOLOGY: dict[str, DishProfile] = {
    "aloo paratha": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "filling", "heavy", "comfort", "bread", "potato", "savory", "north_indian", "homely", "pan_cooked", "handheld", "veg"}),
        short_desc="Hot stuffed wheat flatbread with spiced potato",
        meal_types=frozenset({"breakfast", "lunch", "dinner"}),
    ),
    "bhel puri": DishProfile(
        temp="cold",
        tags=frozenset({"cold", "room", "crispy", "crunchy", "tangy", "snack", "light", "street_food", "quick_bite", "sweet_chutney", "puffed_rice", "veg"}),
        short_desc="Crunchy puffed rice tossed with tangy chutney",
        meal_types=frozenset({"snack"}),
    ),
    "butter chicken": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "creamy", "rich", "buttery", "gravy", "curry", "comfort", "filling", "heavy", "chicken", "savory", "north_indian", "protein_rich", "dairy_likely"}),
        short_desc="Hot creamy tomato-butter chicken curry",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "chettinad chicken": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "gravy", "curry", "savory", "filling", "chicken", "south_indian", "protein_rich", "roasted_spice", "dinner_style"}),
        short_desc="Piping hot peppery Chettinad chicken curry",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "chicken kathi roll": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "handheld", "wrap", "bread", "filling", "chicken", "street_food", "snack", "quick_bite", "savory", "protein_rich"}),
        short_desc="Warm paratha wrap stuffed with spiced chicken",
        meal_types=frozenset({"snack", "lunch", "dinner"}),
    ),
    "chilli paneer": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "crispy", "dry", "stir_fry", "saucy", "tangy", "starter", "snack", "paneer", "savory", "chinese", "protein_rich", "dairy_likely", "fried"}),
        short_desc="Hot wok-tossed crispy paneer in chilli sauce",
        meal_types=frozenset({"snack", "lunch", "dinner"}),
    ),
    "chocolate brownie": DishProfile(
        temp="warm",
        tags=frozenset({"warm", "sweet", "dessert", "rich", "creamy", "baked", "indulgent", "sugar", "egg", "chocolate"}),
        short_desc="Warm fudgy baked chocolate brownie",
        meal_types=frozenset({"dessert", "snack"}),
    ),
    "chole bhature": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "filling", "heavy", "comfort", "fried", "crispy", "bread", "gravy", "curry", "chickpeas", "savory", "north_indian", "indulgent"}),
        short_desc="Hot spiced chickpeas with puffed fried bhature",
        meal_types=frozenset({"breakfast", "lunch", "dinner"}),
    ),
    "crab masala": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "gravy", "curry", "savory", "filling", "seafood", "crab", "protein_rich", "coastal"}),
        short_desc="Hot coastal masala crab curry",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "dabeli": DishProfile(
        temp="room",
        tags=frozenset({"room", "warm", "handheld", "snack", "bread", "potato", "tangy", "sweet_chutney", "street_food", "quick_bite", "crispy", "veg"}),
        short_desc="Spiced potato bun with chutneys & peanuts",
        meal_types=frozenset({"snack"}),
    ),
    "dal makhani": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "creamy", "rich", "buttery", "gravy", "curry", "comfort", "filling", "heavy", "dal", "lentils", "savory", "north_indian", "homely", "dairy_likely", "veg"}),
        short_desc="Slow-simmered creamy black lentil dal",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "egg biryani": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "filling", "heavy", "comfort", "rice", "biryani", "egg", "savory", "protein_rich", "aromatic"}),
        short_desc="Steaming fragrant basmati rice with spiced eggs",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "egg fried rice": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "dry", "stir_fry", "rice", "egg", "savory", "chinese", "filling", "quick_bite", "comfort"}),
        short_desc="Hot wok-tossed fried rice with scrambled egg",
        meal_types=frozenset({"lunch", "dinner", "snack"}),
    ),
    "fish fry": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "crispy", "crunchy", "fried", "dry", "starter", "snack", "seafood", "fish", "savory", "protein_rich", "coastal"}),
        short_desc="Hot crisp masala-crusted fried fish",
        meal_types=frozenset({"snack", "lunch", "dinner"}),
    ),
    "fruit custard": DishProfile(
        temp="cold",
        tags=frozenset({"cold", "sweet", "dessert", "creamy", "light", "refreshing", "fresh", "sugar", "dairy_likely", "veg"}),
        short_desc="Chilled creamy vanilla custard with fruit",
        meal_types=frozenset({"dessert", "snack"}),
    ),
    "grilled chicken bowl": DishProfile(
        temp="warm",
        tags=frozenset({"warm", "hot", "grilled", "roasted", "healthy", "light", "fresh", "clean", "protein_rich", "chicken", "savory", "non_fried", "diet", "gym"}),
        short_desc="Warm grilled chicken wholesome bowl",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "gulab jamun": DishProfile(
        temp="warm",
        tags=frozenset({"warm", "hot", "sweet", "dessert", "soft", "rich", "indulgent", "sugar", "dairy_likely", "veg"}),
        short_desc="Warm syrupy milk dumplings",
        meal_types=frozenset({"dessert"}),
    ),
    "hyderabadi chicken biryani": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "filling", "heavy", "comfort", "rice", "biryani", "chicken", "savory", "protein_rich", "aromatic"}),
        short_desc="Steaming aromatic Hyderabadi chicken biryani",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "idli sambar": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "soft", "steamed", "light", "healthy", "non_fried", "comfort", "homely", "dal", "lentils", "rice", "soupy", "savory", "south_indian", "easy_digest", "veg"}),
        short_desc="Steamed soft idlis with hot lentil sambar",
        meal_types=frozenset({"breakfast", "lunch", "dinner", "snack"}),
    ),
    "jeera rice": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "light", "soft", "comfort", "homely", "rice", "dry", "non_fried", "savory", "north_indian", "easy_digest", "veg"}),
        short_desc="Hot fluffy cumin-tempered basmati rice",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "kadai paneer": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "gravy", "curry", "filling", "comfort", "paneer", "savory", "north_indian", "protein_rich", "dairy_likely", "veg"}),
        short_desc="Hot paneer cooked with peppers in spiced gravy",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "kung pao chicken": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "dry", "stir_fry", "saucy", "starter", "chicken", "savory", "chinese", "protein_rich", "nutty"}),
        short_desc="Hot wok-tossed chicken in savoury chilli sauce",
        meal_types=frozenset({"lunch", "dinner", "snack"}),
    ),
    "lemon rice": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "light", "tangy", "zesty", "rice", "dry", "comfort", "homely", "non_fried", "savory", "south_indian", "easy_digest", "veg"}),
        short_desc="Warm tangy lemon-tempered rice",
        meal_types=frozenset({"breakfast", "lunch", "dinner"}),
    ),
    "masala dosa": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "crispy", "crunchy", "comfort", "potato", "savory", "south_indian", "quick_bite", "snack", "veg"}),
        short_desc="Hot crispy dosa filled with spiced potato",
        meal_types=frozenset({"breakfast", "lunch", "dinner", "snack"}),
    ),
    "medu vada": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "crispy", "crunchy", "fried", "snack", "starter", "quick_bite", "lentils", "savory", "south_indian", "veg"}),
        short_desc="Hot golden crispy urad dal fritters",
        meal_types=frozenset({"breakfast", "snack"}),
    ),
    "millet khichdi": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "soft", "comfort", "homely", "light", "healthy", "non_fried", "clean", "dal", "lentils", "soupy", "savory", "easy_digest", "diet", "veg"}),
        short_desc="Warm comforting millet & lentil khichdi",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "mutton biryani": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "filling", "heavy", "comfort", "rice", "biryani", "mutton", "savory", "protein_rich", "aromatic", "indulgent"}),
        short_desc="Steaming slow-cooked mutton dum biryani",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "mysore masala dosa": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "crispy", "crunchy", "potato", "savory", "south_indian", "snack", "quick_bite", "veg"}),
        short_desc="Hot crisp dosa with fiery red chutney & potato",
        meal_types=frozenset({"breakfast", "lunch", "dinner", "snack"}),
    ),
    "paneer biryani": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "filling", "heavy", "comfort", "rice", "biryani", "paneer", "savory", "protein_rich", "dairy_likely", "aromatic", "veg"}),
        short_desc="Steaming spiced basmati rice with paneer",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "paneer butter masala": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "creamy", "rich", "buttery", "gravy", "curry", "comfort", "filling", "heavy", "paneer", "savory", "north_indian", "protein_rich", "dairy_likely", "veg"}),
        short_desc="Hot rich creamy tomato-butter paneer curry",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "paneer tikka salad": DishProfile(
        temp="room",
        tags=frozenset({"room", "cold", "fresh", "healthy", "light", "clean", "salad", "grilled", "non_fried", "protein_rich", "paneer", "savory", "diet", "gym", "dairy_likely", "veg"}),
        short_desc="Fresh salad bowl topped with grilled paneer",
        meal_types=frozenset({"lunch", "dinner", "snack"}),
    ),
    "pani puri": DishProfile(
        temp="cold",
        tags=frozenset({"cold", "crispy", "crunchy", "tangy", "zesty", "soupy", "snack", "light", "street_food", "quick_bite", "sweet_chutney", "potato", "refreshing", "veg"}),
        short_desc="Cold tangy spiced water with crisp puris",
        meal_types=frozenset({"snack"}),
    ),
    "pav bhaji": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "buttery", "rich", "filling", "comfort", "bread", "potato", "savory", "street_food", "snack", "dairy_likely", "veg"}),
        short_desc="Piping hot buttered veg bhaji with toasted pav",
        meal_types=frozenset({"snack", "lunch", "dinner"}),
    ),
    "peanut chikki": DishProfile(
        temp="room",
        tags=frozenset({"room", "sweet", "dessert", "crispy", "crunchy", "snack", "quick_bite", "sugar", "nutty", "veg"}),
        short_desc="Crunchy roasted peanut & jaggery brittle",
        meal_types=frozenset({"dessert", "snack"}),
    ),
    "prawn curry": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "gravy", "curry", "savory", "filling", "seafood", "prawns", "protein_rich", "coastal"}),
        short_desc="Hot aromatic coastal prawn curry",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "quinoa salad": DishProfile(
        temp="cold",
        tags=frozenset({"cold", "room", "fresh", "refreshing", "healthy", "light", "clean", "salad", "non_fried", "diet", "gym", "veg"}),
        short_desc="Chilled fresh quinoa & crisp vegetable salad",
        meal_types=frozenset({"lunch", "dinner", "snack"}),
    ),
    "rasmalai": DishProfile(
        temp="cold",
        tags=frozenset({"cold", "sweet", "dessert", "creamy", "rich", "soft", "refreshing", "sugar", "dairy_likely", "veg"}),
        short_desc="Chilled soft cottage-cheese discs in sweet milk",
        meal_types=frozenset({"dessert"}),
    ),
    "rava upma": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "soft", "light", "comfort", "homely", "non_fried", "savory", "south_indian", "easy_digest", "veg"}),
        short_desc="Hot savoury semolina upma tempered with mustard",
        meal_types=frozenset({"breakfast", "snack"}),
    ),
    "rogan josh": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "gravy", "curry", "rich", "comfort", "filling", "heavy", "mutton", "savory", "north_indian", "protein_rich"}),
        short_desc="Hot slow-braised Kashmiri mutton curry",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "schezwan fried rice": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "dry", "stir_fry", "rice", "savory", "chinese", "filling", "quick_bite", "veg"}),
        short_desc="Hot fiery wok-tossed Schezwan fried rice",
        meal_types=frozenset({"lunch", "dinner", "snack"}),
    ),
    "sprouts chaat": DishProfile(
        temp="cold",
        tags=frozenset({"cold", "room", "fresh", "refreshing", "healthy", "light", "clean", "tangy", "salad", "snack", "non_fried", "protein_rich", "diet", "gym", "veg"}),
        short_desc="Fresh tangy sprouted legumes chaat",
        meal_types=frozenset({"breakfast", "snack", "lunch"}),
    ),
    "vada pav": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "crispy", "fried", "handheld", "bread", "potato", "snack", "street_food", "quick_bite", "savory", "veg"}),
        short_desc="Warm potato fritter stuffed in soft pav",
        meal_types=frozenset({"snack", "breakfast"}),
    ),
    "veg dum biryani": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "filling", "heavy", "comfort", "rice", "biryani", "savory", "aromatic", "veg"}),
        short_desc="Steaming fragrant vegetable dum biryani",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "veg hakka noodles": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "dry", "stir_fry", "noodles", "savory", "chinese", "comfort", "filling", "quick_bite", "veg"}),
        short_desc="Hot wok-tossed vegetables & hakka noodles",
        meal_types=frozenset({"lunch", "dinner", "snack"}),
    ),
    "veg manchurian": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "saucy", "tangy", "starter", "snack", "fried", "savory", "chinese", "sweet_chutney", "veg"}),
        short_desc="Hot crispy veg balls in tangy Manchurian glaze",
        meal_types=frozenset({"snack", "lunch", "dinner"}),
    ),
    "veg thali": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "filling", "heavy", "comfort", "homely", "rice", "dal", "curry", "gravy", "savory", "veg"}),
        short_desc="Hot complete vegetarian meal platter",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
    "veg thali (coastal)": DishProfile(
        temp="hot",
        tags=frozenset({"hot", "warm", "filling", "heavy", "comfort", "homely", "rice", "dal", "curry", "gravy", "savory", "coastal", "veg"}),
        short_desc="Hot coastal-style complete vegetarian thali",
        meal_types=frozenset({"lunch", "dinner"}),
    ),
}


def base_key(dish_name: str) -> str:
    """Normalize portion suffixes like '(Combo)', '(Large)', '(Regular)', '(Special)'."""
    return re.sub(
        r"\s*\((Combo|Large|Regular|Special)\)$",
        "",
        (dish_name or "").strip(),
        flags=re.I,
    ).strip().lower()


def get_dish_profile(dish_name: str, cuisine: str = "") -> DishProfile:
    key = base_key(dish_name)
    if key in DISH_ONTOLOGY:
        return DISH_ONTOLOGY[key]
    # Conservative fallback for unexpected dish names
    c = (cuisine or "").lower()
    if "dessert" in c:
        return DishProfile("cold", frozenset({"sweet", "dessert", "sugar"}), "Sweet dessert item", frozenset({"dessert"}))
    if "healthy" in c:
        return DishProfile("room", frozenset({"healthy", "light", "fresh"}), "Fresh healthy bowl", frozenset({"lunch", "dinner"}))
    return DishProfile("hot", frozenset({"hot", "warm", "savory"}), "Freshly prepared dish", frozenset({"lunch", "dinner"}))


def matches_attribute_filters(
    profile: DishProfile,
    *,
    preferred_temps: list[str] | None = None,
    required_tags: list[str] | None = None,
    avoid_tags: list[str] | None = None,
) -> tuple[bool, float, list[str]]:
    """
    Evaluate whether a dish matches semantic temperature/style/meal/negative filters.
    Returns (matches, relevance_bonus, matched_reasons).
    - `preferred_temps`: HARD exclusion (e.g. cold Pani Puri NEVER passes 'hot' food!).
    - `avoid_tags`: HARD exclusion (e.g. 'no rice' excludes rice dishes!).
    - `required_tags`: dish must match ALL required tags? No — grouped cleanly by dimension
      in the caller; here every required tag is checked (AND across distinct concepts).
    """
    reasons: list[str] = []
    bonus = 0.0

    if preferred_temps:
        if profile.temp not in preferred_temps:
            return False, -100.0, [f"served {profile.temp}"]
        if profile.temp == preferred_temps[0]:
            bonus += 18.0
            reasons.append(f"served {profile.temp}")
        else:
            bonus += 10.0
            reasons.append(f"served {profile.temp}")

    if avoid_tags:
        hit_bad = [t for t in avoid_tags if t in profile.tags]
        if hit_bad:
            return False, -100.0, [f"contains {', '.join(hit_bad)}"]

    if required_tags:
        missing = [t for t in required_tags if t not in profile.tags and t not in profile.meal_types]
        if missing:
            return False, -50.0, [f"not {missing[0]}"]
        bonus += 16.0 * len(required_tags)
        reasons.extend(required_tags[:2])

    return True, bonus, reasons


# Unlisted food dictionary -> honest "we don't have X right now" + closest ontology match
UNLISTED_FOOD_MAP: list[tuple[re.Pattern, dict[str, Any]]] = [
    (
        re.compile(r"\b(?:french\s*fries|peri\s*peri\s*fries|fries|potato\s*wedges|wedges|chips|nuggets|pakora|bhajiya|samosa|kachori|spring\s*rolls?|chilli\s*potato|honey\s*chilli\s*potato)\b", re.I),
        {
            "key": "unlisted_crispy_snack",
            "preferred_bases": ["medu vada", "vada pav", "masala dosa", "mysore masala dosa", "fish fry", "chilli paneer", "veg manchurian"],
            "temp": "hot",
            "note": "something hot and crispy",
        },
    ),
    (
        re.compile(r"\b(?:pizza|burger|burgers|sandwich|sandwiches|sub|subway|taco|tacos|quesadilla|hot\s*dog|shawarma|frankie|puff)\b", re.I),
        {
            "key": "unlisted_handheld",
            "preferred_bases": ["vada pav", "chicken kathi roll", "pav bhaji", "aloo paratha", "dabeli", "chilli paneer", "masala dosa"],
            "temp": "hot",
            "note": "something filling and handheld",
        },
    ),
    (
        re.compile(r"\b(?:momos?|dim\s*sum|ramen|pasta|mac\s+and\s+cheese|sushi|spaghetti|manchow|soup|maggi|thukpa|chow\s*mein|chowmein)\b", re.I),
        {
            "key": "unlisted_noodle_comfort",
            "preferred_bases": ["veg hakka noodles", "veg manchurian", "schezwan fried rice", "egg fried rice", "chilli paneer", "kung pao chicken", "millet khichdi"],
            "temp": "hot",
            "note": "something warm, slurpy, or Indo-Chinese",
        },
    ),
    (
        re.compile(r"\b(?:naan|roti|chapati|kulcha|butter\s+naan|rajma|palak\s+paneer|shahi\s+paneer|malai\s+kofta|dal\s+tadka|dal\s+fry|aloo\s+gobi|bhindi|korma|nihari|haleem|keema|tandoori\s+chicken|chicken\s+tikka|paneer\s+tikka|kebab|kebabs|lollipop)\b", re.I),
        {
            "key": "unlisted_indian_classic",
            "preferred_bases": ["paneer butter masala", "kadai paneer", "dal makhani", "butter chicken", "chole bhature", "aloo paratha", "rogan josh", "chettinad chicken", "veg thali", "fish fry"],
            "temp": "hot",
            "note": "closest Indian favourites",
        },
    ),
    (
        re.compile(r"\b(?:poha|dhokla|chilla|oats|uttapam|appam|puttu|pongal|bisi\s+bele|curd\s+rice|pancake|pancakes|waffle|waffles|toast|omelette|omelet)\b", re.I),
        {
            "key": "unlisted_breakfast",
            "preferred_bases": ["idli sambar", "rava upma", "masala dosa", "medu vada", "aloo paratha", "lemon rice", "sprouts chaat"],
            "temp": "hot",
            "note": "light breakfast-style dishes",
        },
    ),
    (
        re.compile(r"\b(?:cake|ice\s*cream|pastry|donut|doughnut|cookie|cookies|sundae|kulfi|falooda|jalebi|halwa|kheer|laddu|ladoo|barfi|payasam|pudding|mousse|tiramisu|cheesecake)\b", re.I),
        {
            "key": "unlisted_sweet",
            "preferred_bases": ["chocolate brownie", "gulab jamun", "rasmalai", "fruit custard", "peanut chikki"],
            "temp": None,
            "note": "closest desserts available",
        },
    ),
    # Also ensure 'no_fried' dishes are clearly tagged non_fried? Not needed since avoid_tags=['fried'] handles them directly!
    (
        re.compile(r"\b(?:coffee|cold\s*coffee|chai|tea|masala\s+chai|lassi|buttermilk|chaas|juice|cola|pepsi|coke|sprite|smoothie|shake|milkshake|boba|mojito|lemonade|drink|drinks|beverage|water)\b", re.I),
        {
            "key": "unlisted_drink",
            "preferred_bases": ["idli sambar", "masala dosa", "vada pav", "medu vada", "bhel puri", "pav bhaji", "fruit custard"],
            "temp": None,
            "note": "light bites you could pair with a drink",
        },
    ),
]


def match_unlisted_food(text: str) -> dict[str, Any] | None:
    low = text.lower().strip()
    for pat, cfg in UNLISTED_FOOD_MAP:
        m = pat.search(low)
        if m:
            return {**cfg, "term": m.group(0).strip()}
    return None
