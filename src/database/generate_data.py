"""Generate reproducible synthetic catalogue data as CSV files in data/.

All brands, products, reviews and users are fictional.
Run: python -m src.database.generate_data
"""
import json
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from config.settings import ROOT
from src.database.catalog import CATEGORIES

SEED = 42
PER_CATEGORY = 120
END_DATE = date(2026, 11, 30)  # fixed so that reruns give identical output
WAREHOUSES = ["Kolkata", "Delhi", "Mumbai", "Bengaluru"]
SERIES = ["Air", "Core", "Edge", "Flex", "Max", "Neo", "Prime", "Pro", "Swift", "Ultra"]
NAMES = ["Aarav", "Diya", "Rohan", "Ananya", "Imran", "Priya", "Sourav", "Meera", "Karan", "Fatima",
         "Arjun", "Sneha", "Joseph", "Lakshmi", "Harpreet", "Nisha"]

# spec key -> (higher is better, praise, complaint). Reviews only say what the specs support.
ASPECTS = {
    "battery_hours": (True, "Battery life is excellent.", "Battery drains faster than I would like."),
    "battery_mah": (True, "The battery easily lasts.", "I have to charge it more often than expected."),
    "battery_days": (True, "I rarely need to charge it.", "Charging is needed too often."),
    "weight_kg": (False, "Light enough to carry all day.", "It is heavy to carry around."),
    "weight_g": (False, "Feels very light.", "Feels bulky."),
    "ram_gb": (True, "Multitasking is smooth.", "It slows down with many apps open."),
    "camera_mp": (True, "Photos look detailed.", "The camera is only average."),
    "capacity_l": (True, "Plenty of storage space.", "Space runs out quickly."),
    "capacity_kg": (True, "Handles large loads well.", "The drum feels small."),
    "speaker_w": (True, "Sound is loud and full.", "The speakers are weak."),
    "driver_mm": (True, "Bass is rich.", "Bass feels thin."),
    "sensor_mp": (True, "Images are sharp.", "Fine detail is limited."),
    "spin_rpm": (True, "Clothes come out nearly dry.", "Clothes stay quite wet after spinning."),
}


def label(key: str) -> str:
    return key.rsplit("_", 1)[0].replace("_", " ") if "_" in key else key


def clamp(x: float, low: float, high: float) -> float:
    return max(low, min(high, x))


def make_spec(rng: random.Random, definition: tuple, tier: float):
    """Return (value, unit, score) where score is the position from 0 (low) to 1 (high)."""
    kind = definition[0]
    if kind == "pick":
        options = definition[1]
        unit = definition[2] if len(definition) > 2 else None
        index = round(clamp(tier + rng.gauss(0, 0.12), 0, 1) * (len(options) - 1))
        return options[index], unit, index / (len(options) - 1)
    _, low, high, step, unit = definition
    position = clamp(tier + rng.gauss(0, 0.2), 0, 1)
    if kind == "inv":
        position = 1 - position
    value = round(low + round((high - low) * position / step) * step, 2)
    value = int(value) if float(value).is_integer() else value
    return value, unit, (value - low) / (high - low)


def make_review(rng: random.Random, quality: float, scores: dict, value_for_money: float):
    rating = int(clamp(round(rng.gauss(quality, 0.8)), 1, 5))
    good, bad = [], []
    for key, score in scores.items():
        if key not in ASPECTS:
            continue
        higher_better, praise, complaint = ASPECTS[key]
        goodness = score if higher_better else 1 - score
        if goodness >= 0.65:
            good.append(praise)
        elif goodness <= 0.3:
            bad.append(complaint)
    if value_for_money > 0:
        good.append("Good value for the price.")
    else:
        bad.append("I think it is a bit overpriced.")

    preferred, other = (good, bad) if rating >= 4 else (bad, good)
    sentences = rng.sample(preferred, min(2, len(preferred)))
    if other and rng.random() < 0.3:
        sentences.append("On the other hand: " + rng.choice(other))
    title = {5: "Loved it", 4: "Happy with it", 3: "It is okay", 2: "Disappointed", 1: "Would not buy again"}[rating]
    opening = {5: "Very pleased.", 4: "Mostly satisfied.", 3: "Mixed experience.",
               2: "Not what I hoped for.", 1: "Poor experience."}[rating]
    return rating, title, " ".join([opening, *sentences])


def generate(seed: int = SEED, per_category: int = PER_CATEGORY) -> dict[str, pd.DataFrame]:
    rng = random.Random(seed)
    brand_names = sorted({b for c in CATEGORIES.values() for b in c["brands"]})
    brand_ids = {name: i for i, name in enumerate(brand_names, 1)}
    categories, products, specs, reviews, inventory = [], [], [], [], []

    for category_id, (category, cfg) in enumerate(CATEGORIES.items(), 1):
        categories.append({"id": category_id, "name": category, "description": cfg["about"]})
        low, high = cfg["price"]
        for n in range(1, per_category + 1):
            product_id = len(products) + 1
            tier = rng.random() ** 1.5  # more budget items than premium ones
            markup = rng.uniform(0.9, 1.12)
            raw_price = clamp(low * (high / low) ** tier * markup, low, high)
            price = max(low, int(raw_price // 100) * 100 + 99) if raw_price > 2000 else int(raw_price)
            mrp = int(price * rng.uniform(1.0, 1.35))
            brand = rng.choice(cfg["brands"])
            singular = category[:-1]
            name = f"{brand} {rng.choice(SERIES)} {cfg['code']}-{n:03d} {singular}"

            values, scores = {}, {}
            for key, definition in cfg["specs"].items():
                value, unit, score = make_spec(rng, definition, tier)
                values[key], scores[key] = (value, unit), score
                numeric = value if isinstance(value, (int, float)) else None
                specs.append({"product_id": product_id, "spec_key": key, "value_text": str(value),
                              "value_num": numeric, "unit": unit})

            features = [f"{label(k)}: {v}{' ' + u if u else ''}" for k, (v, u) in values.items()]
            use = cfg["uses"][min(int(tier * len(cfg["uses"])), len(cfg["uses"]) - 1)]
            description = (f"The {name} is a {singular.lower()} from {brand} designed for {use}. "
                           f"Key specifications: {'; '.join(features)}.")

            # About 5% have no reviews, to exercise the "information unavailable" path.
            review_total = 0 if rng.random() < 0.05 else rng.randint(2, 12)
            quality = clamp(rng.gauss(3.8, 0.55), 1.8, 4.9)
            value_for_money = 1.0 - markup + rng.gauss(0, 0.05)
            ratings = []
            for _ in range(review_total):
                rating, title, body = make_review(rng, quality, scores, value_for_money)
                ratings.append(rating)
                reviews.append({"id": len(reviews) + 1, "product_id": product_id,
                                "reviewer_name": rng.choice(NAMES), "rating": rating, "title": title,
                                "body": body, "verified": int(rng.random() < 0.8),
                                "created_at": END_DATE - timedelta(days=rng.randint(0, 700))})

            products.append({
                "id": product_id, "sku": f"{cfg['code']}-{n:04d}", "name": name,
                "category_id": category_id, "brand_id": brand_ids[brand], "description": description,
                "features": json.dumps(features), "price": price, "mrp": mrp,
                "avg_rating": round(sum(ratings) / len(ratings), 2) if ratings else None,
                "review_count": len(ratings),
                "image_url": f"https://placehold.co/600x400?text={cfg['code']}-{n:03d}",
                "is_active": 1,
            })

            out_of_stock = rng.random() < 0.08
            for warehouse in rng.sample(WAREHOUSES, rng.randint(1, 3)):
                quantity = 0 if out_of_stock else rng.randint(1, 60)
                inventory.append({"product_id": product_id, "warehouse": warehouse, "quantity": quantity,
                                  "reserved": rng.randint(0, min(3, max(quantity - 1, 0)))})

    users = [{"id": i, "display_name": f"Demo User {i}"} for i in range(1, 6)]
    wanted = [("Laptops", "60000", "battery"), ("Smartphones", "25000", "camera"), ("Headphones", "5000", "comfort"),
              ("Running Shoes", "6000", "cushioning"), ("Televisions", "45000", "sound")]
    preferences = [{"user_id": i, "pref_key": k, "pref_value": v}
                   for i, row in enumerate(wanted, 1)
                   for k, v in zip(("favourite_category", "max_budget", "priority"), row)]

    # Order matters: parents before children, so foreign keys are satisfied on load.
    tables = {
        "categories": categories,
        "brands": [{"id": i, "name": n} for n, i in brand_ids.items()],
        "products": products, "product_specifications": specs, "reviews": reviews,
        "inventory": inventory, "users": users, "user_preferences": preferences,
    }
    return {name: pd.DataFrame(rows) for name, rows in tables.items()}


def main(out_dir: Path = ROOT / "data") -> None:
    out_dir.mkdir(exist_ok=True)
    for name, frame in generate().items():
        frame.to_csv(out_dir / f"{name}.csv", index=False)
        print(f"{name:24} {len(frame):>6} rows")


if __name__ == "__main__":
    main()
