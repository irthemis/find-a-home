import re
from urllib.parse import urlencode

from selenium import webdriver
from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.support import expected_conditions
from selenium.webdriver.support.ui import WebDriverWait


def build_homes_url(city: str, state: str, filters: dict) -> str:
    path = filters.pop("path")
    query_string = urlencode(filters)
    return f"https://www.homes.com/{city.lower()}-{state.lower()}/{path}?{query_string}"


def extract_details(details_elements: list) -> tuple:
    beds = baths = sqft = None
    for item in details_elements:
        text = item.text.strip()
        if "Bed" in text:
            beds = text
        elif "Bath" in text:
            baths = text
        elif "Sq Ft" in text:
            sqft = text
    return beds, baths, sqft


def fetch_homes_listings(city: str, state: str, filters: dict) -> list[dict]:
    url = build_homes_url(city, state, filters)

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

        homes = []
        containers = driver.find_elements(By.CLASS_NAME, "for-sale-content-container")

        for c in containers:
            try:
                price = c.find_element(By.CLASS_NAME, "price-container").text.strip()
                pattern = r"[^0-9.]"
                price = float(re.sub(pattern, "", price))
                details_list = c.find_element(
                    By.CLASS_NAME,
                    "detailed-info-container",
                ).find_elements(By.TAG_NAME, "li")
                beds, baths, sqft = extract_details(details_list)

                address = c.find_element(By.CLASS_NAME, "property-name").text.strip()
                agent = c.find_element(By.CLASS_NAME, "agent-name").text.strip()
                agency = c.find_element(By.CLASS_NAME, "agency-name").text.strip()
                description = c.find_element(
                    By.CLASS_NAME,
                    "property-description",
                ).text.strip()

                homes.append(
                    {
                        "price": price,
                        "bedrooms": beds,
                        "bathrooms": baths,
                        "sqft": sqft,
                        "address": address,
                        "agent": agent,
                        "agency": agency,
                        "description": description,
                    },
                )

            except (
                NoSuchElementException,
                StaleElementReferenceException,
                ValueError,
            ) as e:
                print(f"Failed fetching homes with: {e}")
                continue

    return homes


if __name__ == "__main__":
    filters = {
        "path": "houses-for-sale/3-to-5-bedroom/",
        "bath-min": 2,
        "bath-max": 5,
        "price-max": 1250000,
    }

    homes = fetch_homes_listings("Syosset", "NY", filters)

    for home in homes:
        print(home)
