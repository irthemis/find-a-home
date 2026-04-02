"""Shared protocol and data types for real estate listing scrapers.

Every site-specific scraper module (e.g. ``homes_com``) implements the
``ListingScraper`` protocol so the CLI and pipeline code stay site-agnostic.
"""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class PropertyListing:
    """Normalized listing data returned by all scrapers.

    Attributes:
        price: Listing price in dollars.
        bedrooms: Bedroom count as displayed (e.g. "3 Beds"), or ``None``.
        bathrooms: Bathroom count as displayed (e.g. "2 Baths"), or ``None``.
        square_feet: Square footage as displayed (e.g. "1,800 Sq Ft"), or ``None``.
        address: Street address of the property.
        agent: Listing agent name.
        agency: Listing agency / brokerage name.
        description: Free-text property description.
    """

    price: float
    bedrooms: str | None
    bathrooms: str | None
    square_feet: str | None
    address: str
    agent: str
    agency: str
    description: str


class ListingScraper(Protocol):
    """Interface that every real estate site scraper must implement."""

    def fetch_listings(
        self,
        city: str,
        state: str,
        path: str,
        filters: dict[str, str | int],
    ) -> list[PropertyListing]:
        """Scrape listings matching the given criteria.

        Args:
            city: City name (e.g. "Brookville").
            state: Two-letter state code (e.g. "NY").
            path: URL path segment for the listing type
                (e.g. "houses-for-sale/3-to-5-bedroom/").
            filters: Query-string filters (e.g. ``{"price-max": 1250000}``).

        Returns:
            List of normalized ``PropertyListing`` objects.
        """
        ...
