"""Seed a demo account so a fresh install looks populated on first sign-in."""
from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import ShortlistItem, User
from .pipeline import run
from .schemas import AnalyzeRequest
from .security import hash_password

log = logging.getLogger(__name__)

DEMO_EMAIL = "demo@reviewlens.app"
DEMO_PASSWORD = "ReviewLens123"


def seed_if_needed(db: Session) -> None:
    existing = db.scalars(select(User).where(User.email == DEMO_EMAIL)).first()
    if existing:
        return
    user = User(
        email=DEMO_EMAIL, name="Demo Shopper", password_hash=hash_password(DEMO_PASSWORD),
        theme_preference="aurora", default_location="Chennai, India",
        two_factor_enabled=False, recovery_email_verified=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    samples = [
        AnalyzeRequest(query="best laptop under 60000", skip_clarification=True, delivery_location="Chennai, India"),
        AnalyzeRequest(query="enakku nalla biryani venum under 300", skip_clarification=True,
                       delivery_location="T. Nagar, Chennai"),
    ]
    for req in samples:
        try:
            run(req, user_id=user.id, db=db)
        except Exception as exc:
            log.warning("Seed analysis failed: %s", exc)

    items = [
        ShortlistItem(user_id=user.id, title="LG 260 L Double Door Refrigerator", platform="amazon",
                      price=24990, rating=4.4, reviews_count=1820, category="product",
                      url="https://www.amazon.in/s?k=LG+refrigerator", target_price=22990,
                      notes="Wait for a festive sale.", source="demo"),
        ShortlistItem(user_id=user.id, title="Madras Kitchen Chicken Biryani", platform="swiggy",
                      price=280, rating=4.5, reviews_count=940, category="food",
                      url="https://www.swiggy.com/search?query=biryani", target_price=250,
                      notes="Order for weekend lunch.", source="demo"),
        ShortlistItem(user_id=user.id, title="Biba Cotton Kurta Set", platform="myntra",
                      price=1899, rating=4.3, reviews_count=610, category="dress",
                      url="https://www.myntra.com/kurta", target_price=1599,
                      notes="Need size M in maroon.", source="demo"),
    ]
    db.add_all(items)
    db.commit()
    log.info("Seeded demo user %s", DEMO_EMAIL)
