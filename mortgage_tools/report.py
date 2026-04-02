"""Markdown report rendering for home purchase analysis."""

import re

from mortgage_tools.types import PurchaseAnalysis


def format_money(amount: float) -> str:
    """Format a dollar amount for display in a Markdown table cell.

    Args:
        amount: Dollar amount to format.

    Returns:
        String like ``$1,050,000.00``.
    """
    return f"${amount:,.2f}"


def slugify(text: str) -> str:
    """Derive a filesystem-safe slug from a human-readable string.

    Args:
        text: Arbitrary text (e.g. an address or location name).

    Returns:
        Lowercased string with non-alphanumeric runs replaced by underscores.
    """
    slug = text.lower()
    slug = re.sub(r"[^a-z0-9]+", "_", slug)
    return slug.strip("_")


def render_purchase_report(analysis: PurchaseAnalysis) -> str:
    """Render a complete purchase analysis as a Markdown document.

    Produces the same report structure as the original ``home_numbers.py``:
    purchase overview, closing costs, cash to close, monthly payments,
    amortization summary, and contextual notes.

    Args:
        analysis: A fully computed ``PurchaseAnalysis``.

    Returns:
        The complete Markdown document as a single string.
    """
    parameters = analysis.parameters
    lines: list[str] = []

    def row(label: str, amount: float, note: str = "") -> None:
        lines.append(f"| {label} | {format_money(amount)} | {note} |")

    def bold_row(label: str, amount: float, note: str = "") -> None:
        lines.append(f"| **{label}** | **{format_money(amount)}** | {note} |")

    def table_header() -> None:
        lines.append("| Item | Amount | Notes |")
        lines.append("|---|---|---|")

    # ── Title ─────────────────────────────────────────────
    title = parameters.location if parameters.location else "Property"
    lines.append("# Home Purchase Analysis")
    lines.append(f"## {title}")
    lines.append("")
    lines.append("---")

    # ── Purchase Overview ─────────────────────────────────
    lines.append("")
    lines.append("## Purchase Overview")
    lines.append("")
    table_header()

    if analysis.effective_list_price != parameters.offer_price:
        row("List Price", analysis.effective_list_price)
        bold_row("Your Offer", parameters.offer_price)
        row(
            "Savings vs. List",
            analysis.effective_list_price - parameters.offer_price,
            "negotiated discount",
        )
    else:
        bold_row("Purchase Price", parameters.offer_price)

    row(
        f"Down Payment ({parameters.down_payment_percentage:.0f}%)",
        analysis.down_payment,
    )
    row(
        f"Loan Amount ({100 - parameters.down_payment_percentage:.0f}%)",
        analysis.loan_amount,
    )
    lines.append(f"| Interest Rate | {parameters.annual_interest_rate:.2f}% fixed {parameters.loan_term_years}-yr | |")
    bold_row("Monthly P&I", analysis.monthly.principal_and_interest)

    # ── Closing Costs ─────────────────────────────────────
    closing = analysis.closing_costs
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## One-Time Closing Costs")

    if closing.mansion_tax > 0 or closing.mortgage_recording_tax > 0 or closing.attorney_fees > 0:
        lines.append("")
        lines.append("### State & Local Taxes")
        lines.append("")
        table_header()
        if closing.mansion_tax > 0:
            rate_percent = "1%" if parameters.offer_price < 2_000_000 else "1.25%"
            row(
                f"Mansion Tax ({rate_percent} of {format_money(parameters.offer_price)})",
                closing.mansion_tax,
                "triggered at $1M+",
            )
        if closing.mortgage_recording_tax > 0:
            row(
                f"Mortgage Recording Tax ({parameters.mortgage_recording_tax_percentage:.2f}% of loan)",
                closing.mortgage_recording_tax,
            )
        if closing.attorney_fees > 0:
            row("Attorney Fees", closing.attorney_fees, "required in NY")

    lines.append("")
    lines.append("### Lender Fees")
    lines.append("")
    table_header()
    row(
        f"Loan Origination ({parameters.origination_percentage:.1f}% of loan)",
        closing.origination_fee,
    )
    row("Appraisal", closing.appraisal)
    row("Underwriting Fee", closing.underwriting)
    row("Credit Report", closing.credit_report)

    lines.append("")
    lines.append("### Title & Recording")
    lines.append("")
    table_header()
    row("Owner's Title Insurance", closing.title_owner_insurance)
    row("Lender's Title Insurance", closing.title_lender_insurance)
    row("Title Search & Exam", closing.title_search)
    row("Survey", closing.survey)
    row("Government Recording Fees", closing.recording_fees)

    lines.append("")
    lines.append("### Inspections")
    lines.append("")
    table_header()
    row("Home Inspection", closing.home_inspection)
    row("Pest Inspection", closing.pest_inspection)

    lines.append("")
    lines.append("### Prepaids & Escrow Reserves")
    lines.append("")
    table_header()
    row(
        "Homeowner's Insurance (1 year)",
        closing.homeowners_insurance_prepaid,
        "paid upfront at closing",
    )
    if closing.flood_insurance_prepaid > 0:
        row(
            "Flood Insurance (1 year)",
            closing.flood_insurance_prepaid,
            "paid upfront at closing",
        )
    row("Property Tax Escrow (3 months)", closing.tax_escrow)
    row("HOI Escrow Reserve (2 months)", closing.homeowners_insurance_escrow)
    row(
        f"Prepaid Mortgage Interest (~{parameters.prepaid_days} days)",
        closing.prepaid_interest,
    )

    lines.append("")
    lines.append("### Closing Cost Total")
    lines.append("")
    table_header()
    bold_row("Total Closing Costs", closing.total)

    # ── Cash to Close ─────────────────────────────────────
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Total Cash Needed to Close")
    lines.append("")
    table_header()
    row("Down Payment", analysis.down_payment)
    row("Closing Costs", closing.total)
    cash_percent = analysis.total_cash_to_close / parameters.offer_price * 100
    bold_row(
        "Total Cash to Close",
        analysis.total_cash_to_close,
        f"{cash_percent:.1f}% of purchase price",
    )

    # ── Monthly Payments ──────────────────────────────────
    monthly = analysis.monthly
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Monthly Payments After Closing")
    lines.append("")
    lines.append("### PITI (Fixed Housing Payment)")
    lines.append("")
    table_header()
    row("Principal & Interest (P&I)", monthly.principal_and_interest)
    row(
        "Property Taxes",
        monthly.property_taxes,
        f"${parameters.annual_property_taxes:,.2f} annually",
    )
    row("Homeowner's Insurance", monthly.homeowners_insurance)
    if parameters.flood_insurance > 0:
        row("Flood Insurance", monthly.flood_insurance)
    bold_row("PITI Total", monthly.piti)

    lines.append("")
    lines.append("### Full Monthly Picture")
    lines.append("")
    table_header()
    row("PITI", monthly.piti)
    row(
        "Maintenance Reserve (1%/yr)",
        monthly.maintenance,
        "roof, HVAC, plumbing, etc.",
    )
    row("Utilities (estimate)", monthly.utilities)
    bold_row("Total Monthly Out-of-Pocket", monthly.total)

    # ── Amortization ──────────────────────────────────────
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(f"## Loan Amortization ({parameters.loan_term_years} Years)")
    lines.append("")
    table_header()
    row("First Month — Interest Portion", analysis.first_month_interest)
    row("First Month — Principal Portion", analysis.first_month_principal)
    row(
        f"Total Paid Over {parameters.loan_term_years} Years",
        analysis.total_paid_over_term,
    )
    row(
        f"Total Interest Over {parameters.loan_term_years} Years",
        analysis.total_interest_over_term,
    )

    # ── Notes ─────────────────────────────────────────────
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Notes & Reminders")
    lines.append("")

    if closing.mansion_tax > 0:
        lines.append(
            f"- **Mansion Tax** — ${closing.mansion_tax:,.2f} is non-negotiable; NY state law for purchases \u2265 $1M."
        )
    if closing.mortgage_recording_tax > 0:
        lines.append(
            "- **Mortgage Recording Tax** — Lender may cover 0.25% of the special "
            "additional portion. Confirm the exact split with your lender."
        )

    private_mortgage_insurance_estimate = analysis.loan_amount * 0.007 / 12
    if parameters.down_payment_percentage < 20:
        lines.append(
            f"- **PMI** — Required (down payment below 20%). Budget ~$0.5\u20131%/yr "
            f"of loan (~${private_mortgage_insurance_estimate:,.0f}/mo) until you "
            "reach 20% equity."
        )
    else:
        lines.append("- **PMI** — None required (20%+ down payment).")

    if parameters.flood_insurance == 0:
        lines.append(
            "- **Flood Insurance** — Not included. If the property is in a FEMA "
            "Special Flood Hazard Area (Zone AE/VE), your lender will require it. "
            "Check [msc.fema.gov](https://msc.fema.gov/portal/search)."
        )

    lines.append(
        "- **Closing cost figures are estimates.** Your lender must provide a "
        "Loan Estimate (LE) within 3 business days of application \u2014 that "
        "document has your exact numbers."
    )
    lines.append(
        "- **Maintenance reserve** (1%/yr) is a rule of thumb. Older homes or those needing work may need 1.5\u20132%."
    )
    lines.append("")

    return "\n".join(lines)
