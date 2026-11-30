"""Realistic price bands for demo listings. There is no free live price feed for Indian marketplaces,
so we estimate the market band for the exact product described (OpenAI if available, else a table)."""
import logging
from functools import lru_cache

from pydantic import BaseModel, Field

from . import llm

log = logging.getLogger(__name__)


class PriceBand(BaseModel):
    low: float = Field(description="Low end of the typical Indian online price in INR")
    high: float = Field(description="High end of the typical Indian online price in INR")


# (low, high) INR per product label; specific keywords below override it.
BASE = {
    "Refrigerator": (12000, 35000), "Washing machine": (13000, 38000), "Air conditioner": (30000, 55000),
    "Television": (14000, 60000), "Laptop": (35000, 90000), "Mobile phone": (10000, 60000),
    "Headphones / earbuds": (1000, 12000), "Watch": (1500, 20000), "Microwave oven": (6000, 18000),
    "Mixer / grinder": (2000, 6000), "Fan": (1800, 5500), "Camera": (30000, 120000),
    "Footwear": (800, 5000), "Furniture": (6000, 45000),
}
KEYWORD_BANDS = {
    ("Refrigerator", "side by side"): (55000, 95000), ("Refrigerator", "side-by-side"): (55000, 95000),
    ("Refrigerator", "french"): (90000, 170000), ("Refrigerator", "single door"): (10000, 19000),
    ("Refrigerator", "double door"): (22000, 45000), ("Refrigerator", "triple"): (35000, 60000),
    ("Television", "oled"): (70000, 180000),
}


def _table(label, desc, default):
    low = desc.lower()
    for (lab, kw), band in KEYWORD_BANDS.items():
        if lab == label and kw in low:
            return band
    return BASE.get(label or "", default)


@lru_cache(maxsize=256)
def _llm_band(desc: str):
    if not llm.llm_available():
        return None
    try:
        from langchain_core.prompts import ChatPromptTemplate

        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "You are a pricing analyst for Indian online marketplaces (Amazon.in, Flipkart). Give the realistic "
             "current price band in INR (low and high) at which popular models matching the description are sold. "
             "Respect every stated spec exactly (brand, capacity, door type, size, ...): a 600 L side-by-side "
             "refrigerator costs far more than a 200 L single door. Return a band no wider than 2.2x."),
            ("human", "{d}"),
        ])
        out = (prompt | llm._chat().with_structured_output(PriceBand)).invoke({"d": desc})
        if 0 < out.low < out.high:
            return float(out.low), float(out.high)
    except Exception as exc:
        log.warning("Price estimate failed, using table: %s", exc)
    return None


def price_band(desc, label, default, budget_max=None):
    """Returns (low, high) in INR for the described product, adjusted to the user's budget."""
    low, high = _llm_band(desc) or _table(label, desc, default)
    if budget_max:
        if low > budget_max:  # budget is below the usual market: stay within it
            low, high = budget_max * 0.6, budget_max * 1.1
        else:
            high = min(high, budget_max * 1.1)
    return low, max(high, low * 1.05)
