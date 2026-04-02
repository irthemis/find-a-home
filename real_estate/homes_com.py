"""Homes.com listing scraper using Selenium (headless Firefox)."""

import logging
import re
from urllib.parse import urlencode

from selenium import webdriver
from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions
from selenium.webdriver.support.ui import WebDriverWait

from real_estate.scraper import PropertyListing

logger = logging.getLogger(__name__)


def _build_url(city: str, state: str, path: str, filters: dict[str, str | int]) -> str:
    """Build a homes.com search URL from components.

    Args:
        city: City name (e.g. "Brookville").
        state: Two-letter state code (e.g. "NY").
        path: URL path segment (e.g. "houses-for-sale/3-to-5-bedroom/").
        filters: Query-string parameters (e.g. ``{"price-max": 1250000}``).

    Returns:
        Fully-qualified homes.com search URL.
    """
    query_string = urlencode(filters)
    return f"https://www.homes.com/{city.lower()}-{state.lower()}/{path}?{query_string}"


def _extract_details(
    detail_elements: list[WebElement],
) -> tuple[str | None, str | None, str | None]:
    """Parse bed/bath/sqft from a listing's detail ``<li>`` elements.

    Args:
        detail_elements: List of ``<li>`` WebElements from the
            ``detailed-info-container``.

    Returns:
        Tuple of (bedrooms, bathrooms, square_feet) display strings,
        each ``None`` if not found.
    """
    bedrooms = bathrooms = square_feet = None
    for item in detail_elements:
        text = item.text.strip()
        if "Bed" in text:
            bedrooms = text
        elif "Bath" in text:
            bathrooms = text
        elif "Sq Ft" in text:
            square_feet = text
    return bedrooms, bathrooms, square_feet


class HomesComScraper:
    """Scraper for homes.com listings.

    Implements the ``ListingScraper`` protocol.
    """

    def fetch_listings(
        self,
        city: str,
        state: str,
        path: str,
        filters: dict[str, str | int],
    ) -> list[PropertyListing]:
        """Scrape homes.com for listings matching the given criteria.

        Opens a headless Firefox browser, navigates to the search URL, waits
        for listing containers to load, and extracts structured data from each.

        Individual listings that fail to parse (e.g. due to DOM changes or
        stale elements) are skipped with a warning rather than aborting the
        entire scrape.

        Args:
            city: City name (e.g. "Brookville").
            state: Two-letter state code (e.g. "NY").
            path: URL path segment for listing type.
            filters: Query-string filters.

        Returns:
            List of successfully parsed ``PropertyListing`` objects.
        """
        url = _build_url(city, state, path, filters)

        options = Options()
        options.add_argument("--headless")
        options.add_argument("--window-size=1920,1080")

        with webdriver.Firefox(options=options) as driver:
            driver.get(url)

            WebDriverWait(driver, 10).until(
                expected_conditions.presence_of_all_elements_located(
                    (By.CLASS_NAME, "for-sale-content-container"),
                ),
            )

            listings: list[PropertyListing] = []
            containers = driver.find_elements(By.CLASS_NAME, "for-sale-content-container")

            for container in containers:
                try:
                    listing = self._parse_container(container)
                    listings.append(listing)
                except (
                    NoSuchElementException,
                    StaleElementReferenceException,
                    ValueError,
                ) as error:
                    logger.warning("Skipping listing: %s", error)
                    continue

        return listings

    def _parse_container(self, container: WebElement) -> PropertyListing:
        """Extract a single listing from its DOM container.

        Args:
            container: The ``for-sale-content-container`` WebElement.

        Returns:
            A parsed ``PropertyListing``.

        Raises:
            NoSuchElementException: If a required element is missing.
            ValueError: If the price cannot be parsed as a number.
        """
        raw_price = container.find_element(By.CLASS_NAME, "price-container").text.strip()
        price = float(re.sub(r"[^0-9.]", "", raw_price))

        detail_elements = container.find_element(By.CLASS_NAME, "detailed-info-container").find_elements(
            By.TAG_NAME, "li"
        )
        bedrooms, bathrooms, square_feet = _extract_details(detail_elements)

        address = container.find_element(By.CLASS_NAME, "property-name").text.strip()
        agent = container.find_element(By.CLASS_NAME, "agent-name").text.strip()
        agency = container.find_element(By.CLASS_NAME, "agency-name").text.strip()
        description = container.find_element(By.CLASS_NAME, "property-description").text.strip()

        return PropertyListing(
            price=price,
            bedrooms=bedrooms,
            bathrooms=bathrooms,
            square_feet=square_feet,
            address=address,
            agent=agent,
            agency=agency,
            description=description,
        )
