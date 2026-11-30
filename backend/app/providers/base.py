from typing import Protocol

from ..schemas import Listing, QueryUnderstanding


class Provider(Protocol):
    """A source of listings for one platform. Implement this to plug in a real API/scraper."""

    def fetch(self, platform: str, q: QueryUnderstanding) -> list[Listing]: ...
