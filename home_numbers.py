"""
Home Purchase Financial Breakdown — Generic CLI Tool

Usage examples:
  # Minimal (required args only)
  python home_numbers.py --offer 1050000 --rate 6.22 --taxes 19575.38

  # Full NY example — output to file
  python home_numbers.py \\
    --offer 1050000 --list 1099999 --rate 6.22 --taxes 19575.38 \\
    --location "2038 Berfond Ct, Merrick, Nassau County, NY" \\
    --down 20 --years 30 --hoi 3500 --flood 0 --utilities 400 \\
    --mrt 1.05 --attorney 2500 \\
    --output merrick.md

  # Non-NY example (no mortgage recording tax or attorney requirement)
  python home_numbers.py \\
    --offer 750000 --rate 7.0 --taxes 8000 \\
    --location "Austin, TX" --no-mansion-tax --output austin.md

  # Generate docs for multiple properties
  python home_numbers.py --offer 1050000 --rate 6.22 --taxes 19575 --location "Merrick, NY" --mrt 1.05 --attorney 2500 --output merrick.md
  python home_numbers.py --offer 850000  --rate 6.50 --taxes 14000 --location "Garden City, NY" --mrt 1.05 --attorney 2500 --output garden_city.md
"""

import argparse
import re


# ─── HELPERS ──────────────────────────────────────────────


def calculate_mortgage_payment(
    principal: float, annual_rate: float, years: int
) -> float:
    monthly_rate: float = annual_rate / 12
    n: int = years * 12
    payment: float = (
        principal
        * (monthly_rate * (1 + monthly_rate) ** n)
        / ((1 + monthly_rate) ** n - 1)
    )
    return payment


def m(amount: float) -> str:
    """Format a dollar amount for a Markdown table cell."""
    return f"${amount:,.2f}"


def slugify(text: str) -> str:
    """Derive a filename slug from an address string."""
    slug = text.lower()
    slug = re.sub(r"[^a-z0-9]+", "_", slug)
    slug = slug.strip("_")
    return slug


# ─── ARGUMENT PARSING ─────────────────────────────────────


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Home purchase financial breakdown calculator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Required
    req = parser.add_argument_group("required")
    req.add_argument(
        "--offer",
        type=float,
        required=True,
        metavar="PRICE",
        help="Your offer / purchase price (e.g. 1050000)",
    )
    req.add_argument(
        "--rate",
        type=float,
        required=True,
        metavar="PCT",
        help="Annual interest rate as a percentage (e.g. 6.22)",
    )
    req.add_argument(
        "--taxes",
        type=float,
        required=True,
        metavar="AMT",
        help="Annual property taxes in dollars (e.g. 19575.38)",
    )

    # Property
    prop = parser.add_argument_group("property")
    prop.add_argument(
        "--list",
        type=float,
        default=None,
        metavar="PRICE",
        help="Listing / asking price (default: same as offer)",
    )
    prop.add_argument(
        "--location",
        type=str,
        default="",
        metavar="NAME",
        help='Display name for the property (e.g. "Merrick, NY")',
    )

    # Loan
    loan = parser.add_argument_group("loan")
    loan.add_argument(
        "--down",
        type=float,
        default=20.0,
        metavar="PCT",
        help="Down payment percentage (default: 20)",
    )
    loan.add_argument(
        "--years",
        type=int,
        default=30,
        metavar="N",
        help="Loan term in years (default: 30)",
    )
    loan.add_argument(
        "--origination",
        type=float,
        default=0.5,
        metavar="PCT",
        help="Loan origination fee as %% of loan (default: 0.5)",
    )

    # Insurance & living costs
    ins = parser.add_argument_group("insurance & living costs")
    ins.add_argument(
        "--hoi",
        type=float,
        default=3500.0,
        metavar="AMT",
        help="Annual homeowner's insurance (default: 3500)",
    )
    ins.add_argument(
        "--flood",
        type=float,
        default=0.0,
        metavar="AMT",
        help="Annual flood insurance — 0 means none (default: 0)",
    )
    ins.add_argument(
        "--utilities",
        type=float,
        default=400.0,
        metavar="AMT",
        help="Monthly utilities estimate (default: 400)",
    )

    # Closing cost overrides
    closing = parser.add_argument_group("closing cost overrides")
    closing.add_argument(
        "--mrt",
        type=float,
        default=0.0,
        metavar="PCT",
        help="Mortgage recording tax rate as %% of loan (default: 0 — set to 1.05 for Nassau County NY)",
    )
    closing.add_argument(
        "--attorney",
        type=float,
        default=0.0,
        metavar="AMT",
        help="Attorney fees at closing (default: 0 — set e.g. 2500 for NY where attorney is required)",
    )
    closing.add_argument(
        "--title-owner",
        type=float,
        default=None,
        metavar="AMT",
        help="Owner's title insurance (default: auto-estimated ~0.5%% of offer)",
    )
    closing.add_argument(
        "--title-lender",
        type=float,
        default=1200.0,
        metavar="AMT",
        help="Lender's title insurance (default: 1200)",
    )
    closing.add_argument(
        "--survey",
        type=float,
        default=2000.0,
        metavar="AMT",
        help="Survey cost (default: 2000)",
    )
    closing.add_argument(
        "--inspection",
        type=float,
        default=750.0,
        metavar="AMT",
        help="Home inspection cost (default: 750)",
    )
    closing.add_argument(
        "--no-mansion-tax",
        action="store_true",
        help="Disable mansion tax even if offer >= $1M (use for non-NY states)",
    )

    return parser.parse_args()


# ─── MAIN ─────────────────────────────────────────────────


def main() -> None:
    args = parse_args()

    # ── Core numbers ──────────────────────────────────────
    offer_price = args.offer
    list_price = args.list if args.list is not None else offer_price
    interest_rate = args.rate / 100
    annual_taxes = args.taxes
    down_pct = args.down / 100
    loan_years = args.years
    location = args.location

    down_payment = offer_price * down_pct
    loan_amount = offer_price - down_payment

    # ── Closing costs ─────────────────────────────────────
    # Mansion tax: NY applies 1% on purchases >= $1M (tiered above $2M)
    # Disabled via --no-mansion-tax for non-NY properties
    if not args.no_mansion_tax and offer_price >= 1_000_000:
        mansion_tax_rate = 0.01 if offer_price < 2_000_000 else 0.0125
        mansion_tax = offer_price * mansion_tax_rate
    else:
        mansion_tax = 0.0

    mrt_rate = args.mrt / 100
    mortgage_rec_tax = loan_amount * mrt_rate

    attorney_fees = args.attorney
    title_owner = (
        args.title_owner if args.title_owner is not None else offer_price * 0.005
    )
    title_lender = args.title_lender
    title_search = 450.0
    recording_fees = 350.0
    survey = args.survey
    origination = loan_amount * (args.origination / 100)
    appraisal = 750.0
    underwriting = 995.0
    credit_report = 50.0
    home_inspection = args.inspection
    pest_inspection = 150.0

    homeowners_ins = args.hoi
    flood_ins_year = args.flood
    tax_escrow = (annual_taxes / 12) * 3  # 3-month reserve
    hoi_escrow = (homeowners_ins / 12) * 2  # 2-month reserve
    prepaid_days = 15
    prepaid_interest = loan_amount * interest_rate / 365 * prepaid_days

    total_closing = (
        mansion_tax
        + mortgage_rec_tax
        + attorney_fees
        + title_owner
        + title_lender
        + title_search
        + origination
        + appraisal
        + underwriting
        + credit_report
        + home_inspection
        + pest_inspection
        + recording_fees
        + survey
        + homeowners_ins
        + flood_ins_year
        + tax_escrow
        + hoi_escrow
        + prepaid_interest
    )

    total_cash_needed = down_payment + total_closing

    # ── Monthly costs ─────────────────────────────────────
    monthly_pi = calculate_mortgage_payment(loan_amount, interest_rate, loan_years)
    monthly_taxes = annual_taxes / 12
    monthly_hoi = homeowners_ins / 12
    monthly_flood = flood_ins_year / 12
    monthly_maintenance = offer_price * 0.01 / 12  # 1% annual rule
    monthly_utilities = args.utilities

    total_monthly_piti = monthly_pi + monthly_taxes + monthly_hoi + monthly_flood
    total_monthly_all = total_monthly_piti + monthly_maintenance + monthly_utilities

    # ── Amortization ──────────────────────────────────────
    monthly_rate = interest_rate / 12
    first_mo_interest = loan_amount * monthly_rate
    first_mo_principal = monthly_pi - first_mo_interest
    total_paid = monthly_pi * loan_years * 12
    total_interest = total_paid - loan_amount

    # ──────────────────────────────────────────────────────
    # BUILD MARKDOWN
    # ──────────────────────────────────────────────────────

    lines: list[str] = []

    def row(label: str, amount: float, note: str = "") -> None:
        note_cell = note if note else ""
        lines.append(f"| {label} | {m(amount)} | {note_cell} |")

    def bold_row(label: str, amount: float, note: str = "") -> None:
        note_cell = note if note else ""
        lines.append(f"| **{label}** | **{m(amount)}** | {note_cell} |")

    def table_header() -> None:
        lines.append("| Item | Amount | Notes |")
        lines.append("|---|---|---|")

    # ── Title ─────────────────────────────────────────────
    title = location if location else "Property"
    lines.append("# Home Purchase Analysis")
    lines.append(f"## {title}")
    lines.append("")
    lines.append("---")

    # ── Purchase Overview ─────────────────────────────────
    lines.append("")
    lines.append("## Purchase Overview")
    lines.append("")
    table_header()
    if list_price != offer_price:
        row("List Price", list_price)
        bold_row("Your Offer", offer_price)
        row("Savings vs. List", list_price - offer_price, "negotiated discount")
    else:
        bold_row("Purchase Price", offer_price)
    row(f"Down Payment ({args.down:.0f}%)", down_payment)
    row(f"Loan Amount ({100 - args.down:.0f}%)", loan_amount)
    lines.append(f"| Interest Rate | {args.rate:.2f}% fixed {loan_years}-yr | |")
    bold_row("Monthly P&I", monthly_pi)

    # ── Closing Costs ─────────────────────────────────────
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## One-Time Closing Costs")

    if mansion_tax > 0 or mortgage_rec_tax > 0 or attorney_fees > 0:
        lines.append("")
        lines.append("### State & Local Taxes")
        lines.append("")
        table_header()
        if mansion_tax > 0:
            rate_pct = "1%" if offer_price < 2_000_000 else "1.25%"
            row(
                f"Mansion Tax ({rate_pct} of {m(offer_price)})",
                mansion_tax,
                "triggered at $1M+",
            )
        if mortgage_rec_tax > 0:
            row(f"Mortgage Recording Tax ({args.mrt:.2f}% of loan)", mortgage_rec_tax)
        if attorney_fees > 0:
            row("Attorney Fees", attorney_fees, "required in NY")

    lines.append("")
    lines.append("### Lender Fees")
    lines.append("")
    table_header()
    row(f"Loan Origination ({args.origination:.1f}% of loan)", origination)
    row("Appraisal", appraisal)
    row("Underwriting Fee", underwriting)
    row("Credit Report", credit_report)

    lines.append("")
    lines.append("### Title & Recording")
    lines.append("")
    table_header()
    row("Owner's Title Insurance", title_owner)
    row("Lender's Title Insurance", title_lender)
    row("Title Search & Exam", title_search)
    row("Survey", survey)
    row("Government Recording Fees", recording_fees)

    lines.append("")
    lines.append("### Inspections")
    lines.append("")
    table_header()
    row("Home Inspection", home_inspection)
    row("Pest Inspection", pest_inspection)

    lines.append("")
    lines.append("### Prepaids & Escrow Reserves")
    lines.append("")
    table_header()
    row("Homeowner's Insurance (1 year)", homeowners_ins, "paid upfront at closing")
    if flood_ins_year > 0:
        row("Flood Insurance (1 year)", flood_ins_year, "paid upfront at closing")
    row("Property Tax Escrow (3 months)", tax_escrow)
    row("HOI Escrow Reserve (2 months)", hoi_escrow)
    row(f"Prepaid Mortgage Interest (~{prepaid_days} days)", prepaid_interest)

    lines.append("")
    lines.append("### Closing Cost Total")
    lines.append("")
    table_header()
    bold_row("Total Closing Costs", total_closing)

    # ── Cash to Close ─────────────────────────────────────
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Total Cash Needed to Close")
    lines.append("")
    table_header()
    row("Down Payment", down_payment)
    row("Closing Costs", total_closing)
    cash_pct = total_cash_needed / offer_price * 100
    bold_row(
        "Total Cash to Close", total_cash_needed, f"{cash_pct:.1f}% of purchase price"
    )

    # ── Monthly Payments ──────────────────────────────────
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Monthly Payments After Closing")
    lines.append("")
    lines.append("### PITI (Fixed Housing Payment)")
    lines.append("")
    table_header()
    row("Principal & Interest (P&I)", monthly_pi)
    row("Property Taxes", monthly_taxes, f"${annual_taxes:,.2f} annually")
    row("Homeowner's Insurance", monthly_hoi)
    if flood_ins_year > 0:
        row("Flood Insurance", monthly_flood)
    bold_row("PITI Total", total_monthly_piti)

    lines.append("")
    lines.append("### Full Monthly Picture")
    lines.append("")
    table_header()
    row("PITI", total_monthly_piti)
    row(
        "Maintenance Reserve (1%/yr)", monthly_maintenance, "roof, HVAC, plumbing, etc."
    )
    row("Utilities (estimate)", monthly_utilities)
    bold_row("Total Monthly Out-of-Pocket", total_monthly_all)

    # ── Amortization ──────────────────────────────────────
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(f"## Loan Amortization ({loan_years} Years)")
    lines.append("")
    table_header()
    row("First Month — Interest Portion", first_mo_interest)
    row("First Month — Principal Portion", first_mo_principal)
    row(f"Total Paid Over {loan_years} Years", total_paid)
    row(f"Total Interest Over {loan_years} Years", total_interest)

    # ── Notes ─────────────────────────────────────────────
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Notes & Reminders")
    lines.append("")

    if mansion_tax > 0:
        lines.append(
            f"- **Mansion Tax** — ${mansion_tax:,.2f} is non-negotiable; NY state law for purchases ≥ $1M."
        )
    if mortgage_rec_tax > 0:
        lines.append(
            "- **Mortgage Recording Tax** — Lender may cover 0.25% of the special additional portion. Confirm the exact split with your lender."
        )
    pmi_est = loan_amount * 0.007 / 12
    if down_pct < 0.20:
        lines.append(
            f"- **PMI** — Required (down payment below 20%). Budget ~$0.5–1%/yr of loan (~${pmi_est:,.0f}/mo) until you reach 20% equity."
        )
    else:
        lines.append("- **PMI** — None required (20%+ down payment).")
    if flood_ins_year == 0:
        lines.append(
            "- **Flood Insurance** — Not included. If the property is in a FEMA Special Flood Hazard Area (Zone AE/VE), your lender will require it. Check [msc.fema.gov](https://msc.fema.gov/portal/search)."
        )
    lines.append(
        "- **Closing cost figures are estimates.** Your lender must provide a Loan Estimate (LE) within 3 business days of application — that document has your exact numbers."
    )
    lines.append(
        "- **Maintenance reserve** (1%/yr) is a rule of thumb. Older homes or those needing work may need 1.5–2%."
    )
    lines.append("")

    # ──────────────────────────────────────────────────────
    # OUTPUT
    # ──────────────────────────────────────────────────────

    output = "\n".join(lines)

    if location:
        path = slugify(location) + ".md"
        with open(path, "w") as f:
            f.write(output + "\n")
        print(path)
    else:
        print(output)


if __name__ == "__main__":
    main()
