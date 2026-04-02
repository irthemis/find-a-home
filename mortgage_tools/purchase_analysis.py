"""Pure computation for home purchase financial analysis.

Takes a ``PurchaseParameters`` and returns a ``PurchaseAnalysis`` containing
every number needed for the markdown report, CSV export, or any other consumer.
"""

from mortgage_tools.rates import calculate_monthly_payment
from mortgage_tools.types import (
    ClosingCosts,
    MonthlyBreakdown,
    PurchaseAnalysis,
    PurchaseParameters,
)


def _calculate_mansion_tax(offer_price: float, *, enabled: bool) -> float:
    """Compute NY mansion tax based on purchase price tier.

    NY applies 1% on purchases >= $1M and 1.25% on purchases >= $2M.
    Returns 0.0 when disabled or below threshold.
    """
    if not enabled or offer_price < 1_000_000:
        return 0.0
    rate = 0.01 if offer_price < 2_000_000 else 0.0125
    return offer_price * rate


def _calculate_closing_costs(parameters: PurchaseParameters, loan_amount: float) -> ClosingCosts:
    """Compute every closing cost line item from purchase parameters.

    Args:
        parameters: Full set of purchase inputs.
        loan_amount: Mortgage principal after down payment.

    Returns:
        Itemized ``ClosingCosts`` breakdown.
    """
    rate_decimal = parameters.annual_interest_rate / 100

    mansion_tax = _calculate_mansion_tax(parameters.offer_price, enabled=parameters.mansion_tax_enabled)
    mortgage_recording_tax = loan_amount * parameters.mortgage_recording_tax_percentage / 100
    origination_fee = loan_amount * parameters.origination_percentage / 100

    title_owner_insurance = (
        parameters.title_owner_insurance
        if parameters.title_owner_insurance is not None
        else parameters.offer_price * 0.005
    )

    tax_escrow = (parameters.annual_property_taxes / 12) * 3
    homeowners_insurance_escrow = (parameters.homeowners_insurance / 12) * 2
    prepaid_interest = loan_amount * rate_decimal / 365 * parameters.prepaid_days

    return ClosingCosts(
        mansion_tax=mansion_tax,
        mortgage_recording_tax=mortgage_recording_tax,
        attorney_fees=parameters.attorney_fees,
        origination_fee=origination_fee,
        appraisal=parameters.appraisal,
        underwriting=parameters.underwriting,
        credit_report=parameters.credit_report,
        title_owner_insurance=title_owner_insurance,
        title_lender_insurance=parameters.title_lender_insurance,
        title_search=parameters.title_search,
        survey=parameters.survey,
        recording_fees=parameters.recording_fees,
        home_inspection=parameters.home_inspection,
        pest_inspection=parameters.pest_inspection,
        homeowners_insurance_prepaid=parameters.homeowners_insurance,
        flood_insurance_prepaid=parameters.flood_insurance,
        tax_escrow=tax_escrow,
        homeowners_insurance_escrow=homeowners_insurance_escrow,
        prepaid_interest=prepaid_interest,
    )


def analyze_purchase(parameters: PurchaseParameters) -> PurchaseAnalysis:
    """Run a complete financial analysis of a home purchase.

    Computes down payment, loan amount, itemized closing costs, monthly PITI,
    and amortization summary.  Reuses ``calculate_monthly_payment`` from
    ``mortgage_tools.rates`` — no duplicated mortgage math.

    Args:
        parameters: All purchase inputs including offer price, rate, and every
            configurable cost item.

    Returns:
        A ``PurchaseAnalysis`` with every computed value needed for reporting.
    """
    down_payment = parameters.offer_price * parameters.down_payment_percentage / 100
    loan_amount = parameters.offer_price - down_payment

    closing_costs = _calculate_closing_costs(parameters, loan_amount)

    monthly_principal_and_interest = calculate_monthly_payment(
        loan_amount, parameters.annual_interest_rate, parameters.loan_term_years
    )

    monthly = MonthlyBreakdown(
        principal_and_interest=monthly_principal_and_interest,
        property_taxes=parameters.annual_property_taxes / 12,
        homeowners_insurance=parameters.homeowners_insurance / 12,
        flood_insurance=parameters.flood_insurance / 12,
        maintenance=parameters.offer_price * parameters.maintenance_rate / 12,
        utilities=parameters.monthly_utilities,
    )

    rate_decimal = parameters.annual_interest_rate / 100
    monthly_rate = rate_decimal / 12
    first_month_interest = loan_amount * monthly_rate
    first_month_principal = monthly_principal_and_interest - first_month_interest

    total_paid_over_term = monthly_principal_and_interest * parameters.loan_term_years * 12
    total_interest_over_term = total_paid_over_term - loan_amount

    return PurchaseAnalysis(
        parameters=parameters,
        down_payment=down_payment,
        loan_amount=loan_amount,
        closing_costs=closing_costs,
        monthly=monthly,
        first_month_interest=first_month_interest,
        first_month_principal=first_month_principal,
        total_paid_over_term=total_paid_over_term,
        total_interest_over_term=total_interest_over_term,
    )
