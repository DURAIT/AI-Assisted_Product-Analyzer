"""Optional live Google Shopping results via SerpAPI (set SERPAPI_KEY)."""
from datetime import date, timedelta

import httpx

from ..config import settings
from ..schemas import Listing, QueryUnderstanding
from .links import placeholder_image, search_url


class SerpApiGoogleProvider:
    def fetch(self, platform: str, q: QueryUnderstanding, location: str = "", n: int = 5) -> list[Listing]:
        params = {
            "engine": "google_shopping", "q": q.english_query + (" price" if q.category == "grocery" else ""), "gl": "in", "hl": "en",
            "api_key": settings.serpapi_key, "location": location or "India",
        }
        resp = httpx.get("https://serpapi.com/search.json", params=params, timeout=20)
        resp.raise_for_status()
        out = []
        for r in resp.json().get("shopping_results", [])[:n]:
            price = r.get("extracted_price")
            if price is None:
                continue
            out.append(Listing(
                platform="google", title=r.get("title", ""), brand=(r.get("source") or "Unknown"),
                category=q.category, price=float(price), rating=float(r.get("rating") or 0),
                review_count=int(r.get("reviews") or 0), delivery_eta=r.get("delivery", "") or "",
                delivery_minutes=3 * 1440,
                delivery_date=(date.today() + timedelta(days=3)).strftime("%a, %d %b") + " (estimate)",
                vendor_name=r.get("source") or "Unknown seller", vendor_location="Online seller", url=r.get("product_link") or r.get("link") or search_url("google", q.english_query),
                image_url=r.get("thumbnail") or "", fallback_image_url=placeholder_image(q.category, q.english_query.title()),
                price_history=[float(price)] * 12, source="live",
            ))
        return out
