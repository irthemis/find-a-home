"""``find-a-home analyze`` subcommand — purchase financial breakdown."""

import argparse
from pathlib import Path

from mortgage_tools.purchase_analysis import analyze_purchase
from mortgage_tools.report import render_purchase_report, slugify
from mortgage_tools.types import PurchaseParameters


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register the ``analyze`` subcommand with its argument groups.

    Args:
        subparsers: The subparsers action from the top-level parser.
    """
    parser = subparsers.add_parser(
        "analyze",
        help="Run a financial breakdown for a home purchase",
        description="Compute closing costs, monthly PITI, and amortization for a property.",
    )
    parser.set_defaults(handler=_run)

    # ── Required ──────────────────────────────────────────
    required = parser.add_argument_group("required")
    required.add_argument(
        "--offer",
        type=float,
        required=True,
        metavar="PRICE",
        help="Your offer / purchase price (e.g. 1050000)",
    )
    required.add_argument(
        "--rate",
        type=float,
        required=True,
        metavar="PERCENT",
        help="Annual interest rate as a percentage (e.g. 6.22)",
    )
    required.add_argument(
        "--taxes",
        type=float,
        required=True,
        metavar="AMOUNT",
        help="Annual property taxes in dollars (e.g. 19575)",
    )

    # ── Property ──────────────────────────────────────────
    property_group = parser.add_argument_group("property")
    property_group.add_argument(
        "--list",
        type=float,
        default=None,
        metavar="PRICE",
        help="Listing / asking price (default: same as offer)",
    )
    property_group.add_argument(
        "--location",
        type=str,
        default="",
        metavar="NAME",
        help='Display name for the property (e.g. "Merrick, NY")',
    )

    # ── Loan ──────────────────────────────────────────────
    loan_group = parser.add_argument_group("loan")
    loan_group.add_argument(
        "--down",
        type=float,
        default=20.0,
        metavar="PERCENT",
        help="Down payment percentage (default: 20)",
    )
    loan_group.add_argument(
        "--years",
        type=int,
        default=30,
        metavar="N",
        help="Loan term in years (default: 30)",
    )
    loan_group.add_argument(
        "--origination",
        type=float,
        default=0.5,
        metavar="PERCENT",
        help="Loan origination fee as %% of loan (default: 0.5)",
    )

    # ── Insurance & living costs ──────────────────────────
    insurance_group = parser.add_argument_group("insurance & living costs")
    insurance_group.add_argument(
        "--homeowners-insurance",
        type=float,
        default=3500.0,
        metavar="AMOUNT",
        help="Annual homeowner's insurance (default: 3500)",
    )
    insurance_group.add_argument(
        "--flood-insurance",
        type=float,
        default=0.0,
        metavar="AMOUNT",
        help="Annual flood insurance — 0 means none (default: 0)",
    )
    insurance_group.add_argument(
        "--utilities",
        type=float,
        default=400.0,
        metavar="AMOUNT",
        help="Monthly utilities estimate (default: 400)",
    )

    # ── Closing cost overrides ────────────────────────────
    closing_group = parser.add_argument_group("closing cost overrides")
    closing_group.add_argument(
        "--mortgage-recording-tax",
        type=float,
        default=0.0,
        metavar="PERCENT",
        help="Mortgage recording tax rate as %% of loan (default: 0 — 1.05 for Nassau County NY)",
    )
    closing_group.add_argument(
        "--attorney",
        type=float,
        default=0.0,
        metavar="AMOUNT",
        help="Attorney fees at closing (default: 0 — e.g. 2500 for NY)",
    )
    closing_group.add_argument(
        "--title-owner",
        type=float,
        default=None,
        metavar="AMOUNT",
        help="Owner's title insurance (default: auto ~0.5%% of offer)",
    )
    closing_group.add_argument(
        "--title-lender",
        type=float,
        default=1200.0,
        metavar="AMOUNT",
        help="Lender's title insurance (default: 1200)",
    )
    closing_group.add_argument(
        "--survey",
        type=float,
        default=2000.0,
        metavar="AMOUNT",
        help="Survey cost (default: 2000)",
    )
    closing_group.add_argument(
        "--inspection",
        type=float,
        default=750.0,
        metavar="AMOUNT",
        help="Home inspection cost (default: 750)",
    )
    closing_group.add_argument(
        "--appraisal",
        type=float,
        default=750.0,
        metavar="AMOUNT",
        help="Appraisal cost (default: 750)",
    )
    closing_group.add_argument(
        "--underwriting",
        type=float,
        default=995.0,
        metavar="AMOUNT",
        help="Underwriting fee (default: 995)",
    )
    closing_group.add_argument(
        "--credit-report",
        type=float,
        default=50.0,
        metavar="AMOUNT",
        help="Credit report fee (default: 50)",
    )
    closing_group.add_argument(
        "--title-search",
        type=float,
        default=450.0,
        metavar="AMOUNT",
        help="Title search & exam fee (default: 450)",
    )
    closing_group.add_argument(
        "--recording-fees",
        type=float,
        default=350.0,
        metavar="AMOUNT",
        help="Government recording fees (default: 350)",
    )
    closing_group.add_argument(
        "--pest-inspection",
        type=float,
        default=150.0,
        metavar="AMOUNT",
        help="Pest inspection cost (default: 150)",
    )
    closing_group.add_argument(
        "--prepaid-days",
        type=int,
        default=15,
        metavar="DAYS",
        help="Days of prepaid mortgage interest (default: 15)",
    )
    closing_group.add_argument(
        "--maintenance-rate",
        type=float,
        default=0.01,
        metavar="RATE",
        help="Annual maintenance reserve as decimal (default: 0.01 = 1%%)",
    )
    closing_group.add_argument(
        "--no-mansion-tax",
        action="store_true",
        help="Disable NY mansion tax even if offer >= $1M",
    )

    # ── Output ────────────────────────────────────────────
    output_group = parser.add_argument_group("output")
    output_group.add_argument(
        "--output",
        type=str,
        default=None,
        metavar="PATH",
        help="Write report to this file (default: stdout, or <location>.md if --location given)",
    )


def _run(args: argparse.Namespace) -> None:
    """Execute the analyze subcommand.

    Args:
        args: Parsed CLI arguments.
    """
    parameters = PurchaseParameters(
        offer_price=args.offer,
        annual_interest_rate=args.rate,
        annual_property_taxes=args.taxes,
        list_price=args.list,
        location=args.location,
        down_payment_percentage=args.down,
        loan_term_years=args.years,
        origination_percentage=args.origination,
        homeowners_insurance=args.homeowners_insurance,
        flood_insurance=args.flood_insurance,
        monthly_utilities=args.utilities,
        mortgage_recording_tax_percentage=args.mortgage_recording_tax,
        attorney_fees=args.attorney,
        title_owner_insurance=args.title_owner,
        title_lender_insurance=args.title_lender,
        survey=args.survey,
        home_inspection=args.inspection,
        appraisal=args.appraisal,
        underwriting=args.underwriting,
        credit_report=args.credit_report,
        title_search=args.title_search,
        recording_fees=args.recording_fees,
        pest_inspection=args.pest_inspection,
        prepaid_days=args.prepaid_days,
        maintenance_rate=args.maintenance_rate,
        mansion_tax_enabled=not args.no_mansion_tax,
    )

    analysis = analyze_purchase(parameters)
    report = render_purchase_report(analysis)

    output_path = args.output
    if output_path is None and args.location:
        output_path = slugify(args.location) + ".md"

    if output_path:
        Path(output_path).write_text(report + "\n")
        print(output_path)
    else:
        print(report)
