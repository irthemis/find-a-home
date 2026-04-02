"""``find-a-home search`` subcommand — scrape listings and export to CSV."""

import argparse
import csv
import time
from pathlib import Path

from mortgage_tools.rates import (
    calculate_monthly_payment,
    get_mortgage_principal,
)
from real_estate.homes_com import HomesComScraper
from real_estate.scraper import PropertyListing


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register the ``search`` subcommand with its argument groups.

    Args:
        subparsers: The subparsers action from the top-level parser.
    """
    parser = subparsers.add_parser(
        "search",
        help="Scrape real estate listings and export enriched CSV",
        description="Search homes.com, enrich listings with mortgage calculations, and write CSV.",
    )
    parser.set_defaults(handler=_run)

    # ── Required ──────────────────────────────────────────
    required = parser.add_argument_group("required")
    required.add_argument(
        "--city",
        type=str,
        required=True,
        help="City to search (e.g. Brookville)",
    )
    required.add_argument(
        "--state",
        type=str,
        required=True,
        help="Two-letter state code (e.g. NY)",
    )

    # ── Search filters ────────────────────────────────────
    filter_group = parser.add_argument_group("search filters")
    filter_group.add_argument(
        "--listing-type",
        type=str,
        default="houses-for-sale",
        help="Listing type slug (default: houses-for-sale)",
    )
    filter_group.add_argument(
        "--bedrooms-min",
        type=int,
        default=None,
        metavar="N",
        help="Minimum number of bedrooms",
    )
    filter_group.add_argument(
        "--bedrooms-max",
        type=int,
        default=None,
        metavar="N",
        help="Maximum number of bedrooms",
    )
    filter_group.add_argument(
        "--bathrooms-min",
        type=int,
        default=None,
        metavar="N",
        help="Minimum number of bathrooms",
    )
    filter_group.add_argument(
        "--bathrooms-max",
        type=int,
        default=None,
        metavar="N",
        help="Maximum number of bathrooms",
    )
    filter_group.add_argument(
        "--price-max",
        type=int,
        default=None,
        metavar="AMOUNT",
        help="Maximum listing price",
    )

    # ── Mortgage enrichment ───────────────────────────────
    mortgage_group = parser.add_argument_group("mortgage enrichment")
    mortgage_group.add_argument(
        "--rate",
        type=float,
        default=None,
        metavar="PERCENT",
        help="Annual interest rate as a percentage (e.g. 6.22). "
        "If omitted, fetches the current 30-year fixed rate from api-ninjas.",
    )
    mortgage_group.add_argument(
        "--down-payment",
        type=float,
        default=20.0,
        metavar="PERCENT",
        help="Down payment percentage for mortgage calc (default: 20)",
    )
    mortgage_group.add_argument(
        "--loan-years",
        type=int,
        default=30,
        help="Loan term in years (default: 30)",
    )

    # ── Output ────────────────────────────────────────────
    output_group = parser.add_argument_group("output")
    output_group.add_argument(
        "--output",
        type=str,
        default="~/homes.csv",
        metavar="PATH",
        help="Output CSV path (default: ~/homes.csv). Date-prefixed automatically.",
    )


def _build_path(args: argparse.Namespace) -> str:
    """Build the URL path segment from listing type and bedroom filters.

    Homes.com encodes bedrooms in the URL path rather than as query
    parameters.  For example, ``houses-for-sale/3-to-5-bedroom/``.

    Args:
        args: Parsed CLI arguments.

    Returns:
        URL path segment like ``houses-for-sale/3-to-5-bedroom/``.
    """
    base = args.listing_type.strip("/")

    if args.bedrooms_min is not None and args.bedrooms_max is not None:
        bedroom_segment = f"{args.bedrooms_min}-to-{args.bedrooms_max}-bedroom"
    elif args.bedrooms_min is not None:
        bedroom_segment = f"{args.bedrooms_min}-bedroom"
    elif args.bedrooms_max is not None:
        bedroom_segment = f"{args.bedrooms_max}-bedroom"
    else:
        return f"{base}/"

    return f"{base}/{bedroom_segment}/"


def _build_filters(args: argparse.Namespace) -> dict[str, str | int]:
    """Build the query-string filter dict from parsed CLI args.

    Args:
        args: Parsed CLI arguments.

    Returns:
        Dict of filter key-value pairs for the scraper URL.
    """
    filters: dict[str, str | int] = {}
    if args.bathrooms_min is not None:
        filters["bath-min"] = args.bathrooms_min
    if args.bathrooms_max is not None:
        filters["bath-max"] = args.bathrooms_max
    if args.price_max is not None:
        filters["price-max"] = args.price_max
    return filters


def _write_csv(listings: list[dict[str, str | float | None]], path: str) -> Path:
    """Write enriched listings to a date-prefixed CSV file.

    Args:
        listings: List of listing dicts with mortgage enrichment fields.
        path: Output path (supports ``~`` expansion). A date prefix is
            prepended to the filename automatically.

    Returns:
        The resolved path the CSV was written to.
    """
    resolved = Path(path).expanduser()
    today = time.strftime("%Y-%m-%d")
    output_path = resolved.parent / f"{today}_{resolved.name}"

    with output_path.open("w", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=listings[0].keys())
        writer.writeheader()
        writer.writerows(listings)

    return output_path


def _enrich_listing(
    listing: PropertyListing,
    mortgage_rate: float,
    down_payment_percentage: float,
    loan_years: int,
) -> dict[str, str | float | None]:
    """Add mortgage calculations to a scraped listing.

    Args:
        listing: A scraped ``PropertyListing``.
        mortgage_rate: Annual interest rate as a percentage.
        down_payment_percentage: Down payment as a percentage.
        loan_years: Loan term in years.

    Returns:
        Dict with all listing fields plus ``monthly_mortgage`` and
        ``down_payment``.
    """
    principal_result = get_mortgage_principal(listing.price, down_payment_percentage)
    monthly_mortgage = calculate_monthly_payment(principal_result.principal, mortgage_rate, loan_years)

    enriched: dict[str, str | float | None] = {
        "price": listing.price,
        "bedrooms": listing.bedrooms,
        "bathrooms": listing.bathrooms,
        "sqft": listing.square_feet,
        "address": listing.address,
        "agent": listing.agent,
        "agency": listing.agency,
        "description": listing.description,
        "monthly_mortgage": monthly_mortgage,
        "down_payment": principal_result.down_payment,
    }
    return enriched


def _run(args: argparse.Namespace) -> None:
    """Execute the search subcommand.

    Args:
        args: Parsed CLI arguments.
    """
    if args.rate is not None:
        mortgage_rate = args.rate
    else:
        from mortgage_tools.rates import get_mortgage_rates

        rates = get_mortgage_rates()
        mortgage_rate = rates.thirty_year_fixed
        print(f"Using current 30-year fixed rate: {mortgage_rate}% (week of {rates.week})")

    scraper = HomesComScraper()
    path = _build_path(args)
    filters = _build_filters(args)
    listings = scraper.fetch_listings(args.city, args.state, path, filters)

    enriched_listings = [
        _enrich_listing(listing, mortgage_rate, args.down_payment, args.loan_years) for listing in listings
    ]

    assert enriched_listings, f"No listings found for {args.city}, {args.state} with the given filters"

    output_path = _write_csv(enriched_listings, args.output)
    print(f"Wrote {len(enriched_listings)} listings to {output_path}")
