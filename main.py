import csv
import time
from pathlib import Path

from mortgage_tools.rates import (
    calculate_monthly_payment,
    get_mortgage_principal,
    get_mortgage_rates,
)
from real_estate.homes import fetch_homes_listings


def write_homes_to_csv(homes: list, path: str) -> None:
    resolved_path = Path(path).expanduser()
    # Add ISO date prefix to filename
    today: str = time.strftime("%Y-%m-%d")
    dir_name, base_name = resolved_path.parent, resolved_path.name
    new_base = f"{today}_{base_name}"
    new_path = dir_name.joinpath(new_base) if dir_name else Path(new_base)
    with new_path.open("w", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=homes[0].keys())
        writer.writeheader()
        writer.writerows(homes)


if __name__ == "__main__":
    state = "NY"
    down_payment_percentage = 20
    mortgage_years = 30
    mortgage_rate = 0.0
    rates = get_mortgage_rates(state=state)
    for r in rates.get("results"):
        if r.get("year") == "thirty_year":
            mortgage_rate = float(r.get("rate"))

    filters = {
        "path": "houses-for-sale/3-to-5-bedroom/",
        "bath-min": 2,
        "bath-max": 5,
        "price-max": 1250000,
    }

    homes = fetch_homes_listings("Brookville", state, filters)

    for home in homes:
        home_principal = get_mortgage_principal(home["price"], down_payment_percentage)
        home["monthly_mortgage"] = calculate_monthly_payment(
            home_principal.get("principal"),
            mortgage_rate,
            mortgage_years,
        )
        home["down_payment"] = home_principal.get("down_payment")

    # Set your desired output path here (relative, absolute, or with ~)
    output_path = "~/homes.csv"
    write_homes_to_csv(homes, output_path)
