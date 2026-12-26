from __future__ import annotations

import json
from pathlib import Path
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models import Dish, Restaurant


def load_dataset(dataset_dir: str | Path | None = None) -> tuple[list[dict], list[dict]]:
    base = Path(dataset_dir or settings.dataset_dir)
    restaurants_path = base / "restaurants.json"
    dishes_path = base / "dishes.json"
    if not restaurants_path.exists() or not dishes_path.exists():
        raise FileNotFoundError(
            f"Competition dataset not found at {base}. Expected restaurants.json and dishes.json."
        )
    restaurants = json.loads(restaurants_path.read_text(encoding="utf-8"))
    dishes = json.loads(dishes_path.read_text(encoding="utf-8"))
    return restaurants, dishes


def seed_database(db: Session, dataset_dir: str | Path | None = None) -> dict[str, int]:
    """Idempotent import preserving exact original IDs (R001..R120, D0001..D3000)."""
    restaurants, dishes = load_dataset(dataset_dir)

    r_inserted = 0
    r_updated = 0
    existing_r = {r.id: r for r in db.query(Restaurant).all()}

    for item in restaurants:
        rid = item["id"]
        if rid in existing_r:
            row = existing_r[rid]
            row.name = item["name"]
            row.city = item["city"]
            row.cuisine = item["cuisine"]
            row.description = item.get("description", "")
            row.lat = float(item["lat"])
            row.lng = float(item["lng"])
            row.rating = float(item["rating"])
            row.open_hours = item["open_hours"]
            row.is_open = bool(item["is_open"])
            row.price_band = int(item.get("price_band", 2))
            r_updated += 1
        else:
            db.add(
                Restaurant(
                    id=rid,
                    name=item["name"],
                    city=item["city"],
                    cuisine=item["cuisine"],
                    description=item.get("description", ""),
                    lat=float(item["lat"]),
                    lng=float(item["lng"]),
                    rating=float(item["rating"]),
                    open_hours=item["open_hours"],
                    is_open=bool(item["is_open"]),
                    price_band=int(item.get("price_band", 2)),
                )
            )
            r_inserted += 1

    db.flush()

    d_inserted = 0
    d_updated = 0
    existing_d = {d.id: d for d in db.query(Dish).all()}

    for item in dishes:
        did = item["id"]
        allergens = list(item.get("allergens") or [])
        if did in existing_d:
            row = existing_d[did]
            row.restaurant_id = item["restaurant_id"]
            row.name = item["name"]
            row.veg_type = item["veg_type"]
            row.jain_friendly = bool(item.get("jain_friendly", False))
            row.spice_level = int(item.get("spice_level", 1))
            row.allergens = allergens
            row.price = int(item["price"])
            row.prep_minutes = int(item["prep_minutes"])
            row.rating = float(item["rating"])
            d_updated += 1
        else:
            db.add(
                Dish(
                    id=did,
                    restaurant_id=item["restaurant_id"],
                    name=item["name"],
                    veg_type=item["veg_type"],
                    jain_friendly=bool(item.get("jain_friendly", False)),
                    spice_level=int(item.get("spice_level", 1)),
                    allergens=allergens,
                    price=int(item["price"]),
                    prep_minutes=int(item["prep_minutes"]),
                    rating=float(item["rating"]),
                )
            )
            d_inserted += 1

    db.commit()
    return {
        "restaurants_total": db.query(Restaurant).count(),
        "dishes_total": db.query(Dish).count(),
        "restaurants_inserted": r_inserted,
        "restaurants_updated": r_updated,
        "dishes_inserted": d_inserted,
        "dishes_updated": d_updated,
    }


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        stats = seed_database(db)
        print("Seed complete:", json.dumps(stats, indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
