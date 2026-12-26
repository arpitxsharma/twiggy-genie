from __future__ import annotations

import math

# Computed deterministically from the 120 competition restaurants per city
CITY_CENTROIDS: dict[str, tuple[float, float]] = {
    "bengaluru": (12.9680, 77.5871),
    "chennai": (13.0689, 80.2747),
    "delhi": (28.6225, 77.2146),
    "hyderabad": (17.3892, 78.4804),
    "mumbai": (19.0590, 72.8782),
    "pune": (18.5116, 73.8745),
}


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(r * c, 2)


def resolve_user_coordinates(city: str, user_lat: float | None, user_lng: float | None) -> tuple[float, float, str]:
    if user_lat is not None and user_lng is not None:
        return user_lat, user_lng, "exact_coordinates"
    coords = CITY_CENTROIDS.get((city or "").strip().lower())
    if coords:
        return coords[0], coords[1], "estimated_city_center"
    return CITY_CENTROIDS["bengaluru"][0], CITY_CENTROIDS["bengaluru"][1], "fallback_default_center"


def calculate_eta(
    prep_minutes: int,
    rest_lat: float,
    rest_lng: float,
    user_city: str,
    user_lat: float | None = None,
    user_lng: float | None = None,
) -> tuple[int, float, str]:
    """
    Delivery ETA = prep_minutes + travel time from restaurant lat/lng to user address.
    Travel estimate assumes ~18 km/h urban scooter speed (~3.3 min/km) + 5 min pickup/dropoff buffer,
    capped reasonably when user coordinates are inferred from city center.
    """
    ulat, ulng, source = resolve_user_coordinates(user_city, user_lat, user_lng)
    dist_km = haversine_km(rest_lat, rest_lng, ulat, ulng)
    travel_min = max(5, round(dist_km * 3.3 + 5))
    # Cap runaway cross-city travel estimates only if city differs and coords are defaulted
    if source != "exact_coordinates" and dist_km > 40:
        travel_min = min(travel_min, 90)
    eta = int(prep_minutes) + int(travel_min)
    return eta, dist_km, source


def calculate_bill(subtotal: int, distance_km: float) -> tuple[int, int, int]:
    """Return (delivery_fee, taxes, total_amount) in integer INR."""
    if subtotal <= 0:
        return 0, 0, 0
    if subtotal >= 499:
        delivery_fee = 19
    else:
        delivery_fee = min(69, max(25, round(20 + distance_km * 4)))
    taxes = round(subtotal * 0.05)  # 5% GST on restaurant food
    total = int(subtotal) + int(delivery_fee) + int(taxes)
    return int(delivery_fee), int(taxes), int(total)
