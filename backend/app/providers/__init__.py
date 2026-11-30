import logging

from ..config import settings
from ..schemas import Listing, QueryUnderstanding
from .demo import DemoProvider
from .serpapi import SerpApiGoogleProvider

log = logging.getLogger(__name__)
_demo = DemoProvider()


def fetch_listings(platform: str, q: QueryUnderstanding, location: str) -> list[Listing]:
    """Pick the best available provider for a platform; fall back to demo data on failure."""
    if platform == "google" and settings.serpapi_key:
        try:
            live = SerpApiGoogleProvider().fetch(platform, q, location)
            if live:
                return live
        except Exception as exc:  # network/quota errors shouldn't break the dashboard
            log.warning("SerpAPI failed, using demo data: %s", exc)
    return _demo.fetch(platform, q, location)
