"""Deterministic synthetic listings so the whole app works offline.

Amazon/Flipkart/Zomato/Swiggy/Zepto/Blinkit have no free public search API, and scraping
them violates their terms. Replace this provider per platform with a licensed data
source (partner API, SerpAPI, Apify, ...) via providers/__init__.py.
"""
import hashlib
import random
from datetime import datetime, timedelta

from ..filters import TYPE_EMOJI, detect_product
from ..pricing import price_band
from .links import placeholder_image, search_url
from ..schemas import Listing, QueryUnderstanding, Review

PLATFORM_FACTOR = {
    "amazon": 1.00, "flipkart": 0.97, "google": 1.03,
    "zomato": 1.12, "swiggy": 1.10, "zepto": 1.04, "blinkit": 1.05,
    "pharmeasy": 0.92, "1mg": 0.95, "apollo": 1.00, "myntra": 1.05, "ajio": 0.96,
}
BRANDS = {
    "product": ["Apex", "Nova", "Zenith", "Orion", "Vertex", "Lumio", "Kairo"],
    "food": ["Madras Kitchen", "Spice Route", "Chettinad Hub", "Biryani Bay", "Urban Tiffin", "Annapoorna"],
    "grocery": ["FreshFarm", "DailyPure", "Nature's Basket", "GreenLeaf", "Amma's Choice", "FarmTrust"],
    "medicine": ["Cipla", "Sun Pharma", "Dr. Reddy's", "Zydus", "Himalaya", "Mankind"],
    "dress": ["Biba", "W", "Libas", "Aurelia", "Fabindia", "Global Desi"],
}
PRICE_RANGE = {"product": (1500, 45000), "food": (120, 650), "grocery": (40, 600),
               "medicine": (30, 900), "dress": (400, 4500)}
POS_REVIEWS = [
    "Excellent quality, totally worth the price.", "Very happy with it, would buy again.",
    "Fast delivery and great value for money.", "Works perfectly, better than expected.",
    "Fresh and tasty, packaging was good.", "Reliable and well built, recommended.",
]
MID_REVIEWS = [
    "Decent for the price, nothing special.", "Okay overall, a few minor issues.",
    "Average quality but delivery was on time.",
]
NEG_REVIEWS = [
    "Disappointed, quality is poor for the price.", "Late delivery and the item was damaged.",
    "Not as described, would not recommend.", "Stopped working quickly, bad experience.",
]
AUTHORS = ["Arun", "Priya", "Karthik", "Divya", "Suresh", "Meena", "Vignesh", "Lakshmi", "Ravi", "Anitha"]


CITIES = ["Chennai", "Bengaluru", "Hyderabad", "Mumbai", "Delhi", "Kolkata", "Coimbatore", "Madurai"]
AREAS = ["Anna Nagar", "T. Nagar", "Adyar", "Velachery", "Indiranagar", "Koramangala", "Gandhipuram", "Salem Main Rd"]
SELLERS = {
    "amazon": ["Appario Retail", "Cloudtail India", "RetailNet Pvt Ltd"],
    "flipkart": ["SuperComNet", "OmniTech Retail", "RetailNet Pvt Ltd"],
    "google": ["Croma", "Reliance Digital", "Vijay Sales"],
}


def _vendor(platform: str, q: QueryUnderstanding, brand: str, location: str, rng: random.Random):
    """Returns (vendor_name, vendor_location, delivery_minutes) derived from the delivery location."""
    loc = location.strip()
    local_city = next((c for c in CITIES if c.lower() in loc.lower()), None)
    if q.category == "food":  # restaurant near the customer
        km = round(rng.uniform(0.6, 7.5), 1)
        return brand, f"{rng.choice(AREAS)}, {loc} (~{km} km away)", int(18 + km * 4 + rng.randint(0, 8))
    if platform in ("zepto", "blinkit", "swiggy") and q.category == "grocery":
        km = round(rng.uniform(0.3, 3.5), 1)
        base = rng.randint(6, 12) if platform != "swiggy" else rng.randint(12, 25)
        return (f"{platform.title()} Dark Store - {rng.choice(AREAS)}", f"{loc} (~{km} km away)",
                int(base + km * 2))
    # marketplace sellers ship from a warehouse city; same city => faster
    city = local_city if (local_city and rng.random() < 0.4) else rng.choice(CITIES)
    days = rng.choice([1, 2]) if (local_city and city == local_city) else 2 + int(
        hashlib.sha256((loc.lower() + city).encode()).hexdigest(), 16) % 4
    seller = rng.choice(SELLERS.get(platform, SELLERS["amazon"]))
    return seller, f"{city} warehouse", days * 1440


def _delivery_date(minutes: int) -> str:
    now = datetime.now()
    dt = now + timedelta(minutes=minutes)
    if minutes < 1440:
        day = "Today" if dt.date() == now.date() else "Tomorrow"
        return f"{day}, {dt.strftime('%I:%M %p').lstrip('0')}"
    return dt.strftime("%a, %d %b")


def _rng(*parts: str) -> random.Random:
    digest = hashlib.sha256("|".join(parts).encode()).hexdigest()
    return random.Random(int(digest[:16], 16))


MODELS = ["Edge Pro", "Prime", "Elite", "Classic", "Signature", "Eon", "Select", "Smart"]


def _describe(q):
    return " ".join([q.original_query, q.english_query, *q.attributes])


def _pick_brand(q, brands, i, rng):
    """Honour a brand the user named; otherwise rotate through real brands that make this product."""
    low = _describe(q).lower()
    named = [b for b in brands if b.lower() in low]
    if named:
        return named[0]
    return brands[(i + int(rng.random() * 100)) % len(brands)] if brands else None


def _product_title(label, brand, q, rng):
    attrs = [a.split(': ', 1)[-1] for a in q.attributes if not a.lower().startswith(('brand', 'capacity'))][:3]
    attrs += [a.split(': ', 1)[-1] for a in q.attributes if a.lower().startswith('capacity')][:1]
    return f"{brand} {label} {rng.choice(MODELS)}" + (f" - {', '.join(attrs)}" if attrs else "")


def _title(q: QueryUnderstanding, brand: str, rng: random.Random) -> str:
    base = q.english_query.strip().title()
    if q.category == "food":
        return f"{brand} – {base}"
    extra = " ".join(q.attributes[:2])
    variant = rng.choice(["Plus", "Pro", "Lite", "Max", "Classic", "Essential"])
    if q.category == "medicine":
        return f"{brand} {base} {rng.choice(['500 mg', '250 mg', '100 ml', '650 mg'])}"
    if q.category == "dress":
        return f"{brand} {base} {rng.choice(['Kurta Set', 'Maxi', 'A-Line', 'Straight Fit'])}"
    if q.category == "grocery":
        return f"{brand} {base} {rng.choice(['500g', '1kg', '250g', '1L'])}"
    return f"{brand} {base} {variant} {extra}".strip()


def _specs(q: QueryUnderstanding, rng: random.Random) -> dict[str, str]:
    if q.category == "food":
        return {
            "Cuisine": rng.choice(["South Indian", "Chettinad", "North Indian", "Chinese"]),
            "Diet": rng.choice(["Veg", "Non-veg", "Both"]),
            "Portion": rng.choice(["Serves 1", "Serves 2", "Family pack"]),
            "Delivery fee": f"₹{rng.choice([0, 19, 29, 39])}",
        }
    if q.category == "medicine":
        return {
            "Form": rng.choice(["Tablet", "Syrup", "Capsule", "Ointment"]),
            "Pack": rng.choice(["Strip of 10", "Bottle 100 ml", "Strip of 15", "Tube 20 g"]),
            "Prescription": rng.choice(["Not required", "Required"]),
            "Expiry": rng.choice(["18+ months", "12+ months", "24+ months"]),
        }
    if q.category == "dress":
        return {
            "Fabric": rng.choice(["Cotton", "Rayon", "Georgette", "Linen"]),
            "Sizes": rng.choice(["S-XXL", "XS-XL", "M-3XL"]),
            "Fit": rng.choice(["Regular", "Relaxed", "Slim"]),
            "Return window": rng.choice(["7 days", "14 days", "30 days"]),
        }
    if q.category == "grocery":
        return {
            "Pack size": rng.choice(["250 g", "500 g", "1 kg", "1 L"]),
            "Freshness": rng.choice(["Packed today", "Best before 5 days", "Best before 30 days"]),
            "Quality grade": rng.choice(["Premium", "Standard", "Organic"]),
        }
    # Sample data: only echo what the user asked for. No verified spec sheet exists, so nothing is invented.
    specs = {f"Requested {i + 1}": a for i, a in enumerate(q.attributes[:5])}
    specs["Spec check"] = "Not verified (sample data)"
    return specs


def _reviews(rating: float, rng: random.Random) -> list[Review]:
    out = []
    for _ in range(rng.randint(3, 5)):
        stars = max(1, min(5, round(rng.gauss(rating, 0.9))))
        pool = POS_REVIEWS if stars >= 4 else MID_REVIEWS if stars == 3 else NEG_REVIEWS
        out.append(Review(author=rng.choice(AUTHORS), rating=stars, text=rng.choice(pool)))
    return out


def _history(price: float, rng: random.Random, weeks: int = 12) -> list[float]:
    vals, p = [], price * rng.uniform(0.9, 1.15)
    for _ in range(weeks - 1):
        vals.append(round(p, 2))
        p *= rng.uniform(0.96, 1.04)
    vals.append(round(price, 2))
    return vals


class DemoProvider:
    def fetch(self, platform: str, q: QueryUnderstanding, location: str = "", n: int = 3) -> list[Listing]:
        label, brands = detect_product(_describe(q)) if q.category == "product" else (None, [])
        lo, hi = price_band(_describe(q), label, PRICE_RANGE[q.category], q.budget_max)
        listings = []
        for i in range(n):
            rng = _rng(q.english_query.lower(), platform, str(i))
            brand = (_pick_brand(q, brands, i, rng) if label else None) or                 BRANDS[q.category][(i + int(rng.random() * 100)) % len(BRANDS[q.category])]
            price = round(rng.uniform(lo, hi) * PLATFORM_FACTOR[platform], -1)
            rating = round(min(5.0, max(2.8, rng.gauss(4.1, 0.4))), 1)
            vendor, vendor_loc, minutes = _vendor(platform, q, brand, location, rng)
            listings.append(Listing(
                platform=platform,
                title=_product_title(label, brand, q, rng) if label else _title(q, brand, rng), brand=brand, category=q.category,
                price=price, rating=rating, review_count=int(rng.lognormvariate(6.5, 1.1)),
                in_stock=rng.random() > 0.12,
                delivery_eta=f"{minutes} mins" if minutes < 1440 else f"{minutes // 1440} day(s)",
                delivery_minutes=minutes, delivery_date=_delivery_date(minutes),
                vendor_name=vendor, vendor_location=vendor_loc, specs=_specs(q, rng), reviews=_reviews(rating, rng),
                price_history=_history(price, rng), source="demo",
                url=search_url(platform, q.english_query), image_url=placeholder_image(q.category, f"{brand} {label or ''}".strip(), TYPE_EMOJI.get(label or "", "")),
                fallback_image_url=placeholder_image(q.category, brand),
            ))
        return listings
