"""Data structures for mortgage calculations and purchase analysis."""

from dataclasses import dataclass
from typing import NamedTuple


class AmortizationEntry(NamedTuple):
    """A single month's payment breakdown in an amortization schedule."""

    monthly_payment: float
    interest_payment: float
    principal_payment: float


@dataclass(frozen=True)
class MortgagePrincipal:
    """Mortgage principal and down payment computed from house price."""

    principal: float
    down_payment: float


@dataclass(frozen=True)
class AmortizationTotals:
    """Aggregate totals from a full amortization schedule."""

    total_payment: float
    total_interest: float
    total_principal: float


@dataclass(frozen=True)
class PurchaseParameters:
    """All inputs for a home purchase financial analysis.

    Every cost that was previously hardcoded is exposed as a field with a
    sensible default.  The CLI maps each field to a ``--flag``.

    Attributes:
        offer_price: The buyer's offer / purchase price in dollars.
        annual_interest_rate: Mortgage rate as a percentage (e.g. 6.22).
        annual_property_taxes: Yearly property tax bill in dollars.
        list_price: Seller's asking price.  ``None`` means same as offer.
        location: Human-readable property name or address.
        down_payment_percentage: Down payment as a percent of offer price.
        loan_term_years: Mortgage term length.
        origination_percentage: Loan origination fee as percent of loan.
        homeowners_insurance: Annual homeowner's insurance premium.
        flood_insurance: Annual flood insurance premium (0 = none).
        monthly_utilities: Estimated monthly utility costs.
        mortgage_recording_tax_percentage: MRT rate as percent of loan
            (e.g. 1.05 for Nassau County, NY).
        attorney_fees: Closing attorney fees (required in some states).
        title_owner_insurance: Owner's title policy.  ``None`` auto-estimates
            at 0.5% of offer price.
        title_lender_insurance: Lender's title policy.
        survey: Property survey cost.
        home_inspection: Home inspection cost.
        appraisal: Appraisal cost.
        underwriting: Lender underwriting fee.
        credit_report: Credit report pull fee.
        title_search: Title search and exam fee.
        recording_fees: Government recording fees.
        pest_inspection: Pest / termite inspection cost.
        prepaid_days: Days of prepaid mortgage interest at closing.
        maintenance_rate: Annual maintenance reserve as a decimal fraction
            of home value (e.g. 0.01 for 1%).
        mansion_tax_enabled: Whether to apply NY mansion tax on offers >= $1M.
    """

    # Required — no defaults
    offer_price: float
    annual_interest_rate: float
    annual_property_taxes: float

    # Optional — sensible defaults
    list_price: float | None = None
    location: str = ""
    down_payment_percentage: float = 20.0
    loan_term_years: int = 30
    origination_percentage: float = 0.5
    homeowners_insurance: float = 3500.0
    flood_insurance: float = 0.0
    monthly_utilities: float = 400.0
    mortgage_recording_tax_percentage: float = 0.0
    attorney_fees: float = 0.0
    title_owner_insurance: float | None = None
    title_lender_insurance: float = 1200.0
    survey: float = 2000.0
    home_inspection: float = 750.0
    appraisal: float = 750.0
    underwriting: float = 995.0
    credit_report: float = 50.0
    title_search: float = 450.0
    recording_fees: float = 350.0
    pest_inspection: float = 150.0
    prepaid_days: int = 15
    maintenance_rate: float = 0.01
    mansion_tax_enabled: bool = True

    def __post_init__(self) -> None:
        """Validate that all input parameters are within acceptable ranges."""
        assert self.offer_price > 0, "Offer price must be positive"
        assert self.annual_interest_rate >= 0, "Interest rate cannot be negative"
        assert self.annual_property_taxes >= 0, "Property taxes cannot be negative"
        assert 0 < self.down_payment_percentage <= 100, "Down payment percentage must be between 0 (exclusive) and 100"
        assert self.loan_term_years > 0, "Loan term must be positive"


@dataclass(frozen=True)
class ClosingCosts:
    """Itemized one-time closing costs for a home purchase.

    Attributes:
        mansion_tax: NY mansion tax (1% at $1M+, 1.25% at $2M+).
        mortgage_recording_tax: Tax on mortgage recording (varies by county).
        attorney_fees: Attorney fees at closing.
        origination_fee: Lender loan origination fee.
        appraisal: Property appraisal cost.
        underwriting: Lender underwriting fee.
        credit_report: Credit report pull fee.
        title_owner_insurance: Owner's title insurance policy.
        title_lender_insurance: Lender's title insurance policy.
        title_search: Title search and examination fee.
        survey: Property survey cost.
        recording_fees: Government recording fees.
        home_inspection: Home inspection cost.
        pest_inspection: Pest / termite inspection cost.
        homeowners_insurance_prepaid: First year HOI paid upfront.
        flood_insurance_prepaid: First year flood insurance paid upfront.
        tax_escrow: Property tax escrow reserve (typically 3 months).
        homeowners_insurance_escrow: HOI escrow reserve (typically 2 months).
        prepaid_interest: Prepaid mortgage interest for days until first payment.
    """

    mansion_tax: float
    mortgage_recording_tax: float
    attorney_fees: float
    origination_fee: float
    appraisal: float
    underwriting: float
    credit_report: float
    title_owner_insurance: float
    title_lender_insurance: float
    title_search: float
    survey: float
    recording_fees: float
    home_inspection: float
    pest_inspection: float
    homeowners_insurance_prepaid: float
    flood_insurance_prepaid: float
    tax_escrow: float
    homeowners_insurance_escrow: float
    prepaid_interest: float

    @property
    def total(self) -> float:
        """Sum of all closing cost line items."""
        return (
            self.mansion_tax
            + self.mortgage_recording_tax
            + self.attorney_fees
            + self.origination_fee
            + self.appraisal
            + self.underwriting
            + self.credit_report
            + self.title_owner_insurance
            + self.title_lender_insurance
            + self.title_search
            + self.survey
            + self.recording_fees
            + self.home_inspection
            + self.pest_inspection
            + self.homeowners_insurance_prepaid
            + self.flood_insurance_prepaid
            + self.tax_escrow
            + self.homeowners_insurance_escrow
            + self.prepaid_interest
        )


@dataclass(frozen=True)
class MonthlyBreakdown:
    """Recurring monthly housing costs after closing.

    Attributes:
        principal_and_interest: Monthly P&I mortgage payment.
        property_taxes: Monthly property tax portion.
        homeowners_insurance: Monthly HOI portion.
        flood_insurance: Monthly flood insurance portion.
        maintenance: Monthly maintenance reserve.
        utilities: Estimated monthly utilities.
    """

    principal_and_interest: float
    property_taxes: float
    homeowners_insurance: float
    flood_insurance: float
    maintenance: float
    utilities: float

    @property
    def piti(self) -> float:
        """Principal, interest, taxes, and insurance — the fixed housing payment."""
        return self.principal_and_interest + self.property_taxes + self.homeowners_insurance + self.flood_insurance

    @property
    def total(self) -> float:
        """Full monthly out-of-pocket including maintenance and utilities."""
        return self.piti + self.maintenance + self.utilities


@dataclass(frozen=True)
class PurchaseAnalysis:
    """Complete result of a home purchase financial analysis.

    Attributes:
        parameters: The original input parameters.
        down_payment: Down payment amount in dollars.
        loan_amount: Mortgage principal after down payment.
        closing_costs: Itemized closing cost breakdown.
        monthly: Recurring monthly cost breakdown.
        first_month_interest: Interest portion of the first monthly payment.
        first_month_principal: Principal portion of the first monthly payment.
        total_paid_over_term: Total dollars paid over the full loan term.
        total_interest_over_term: Total interest paid over the full loan term.
    """

    parameters: PurchaseParameters
    down_payment: float
    loan_amount: float
    closing_costs: ClosingCosts
    monthly: MonthlyBreakdown
    first_month_interest: float
    first_month_principal: float
    total_paid_over_term: float
    total_interest_over_term: float

    @property
    def effective_list_price(self) -> float:
        """List price, defaulting to offer price when not specified."""
        if self.parameters.list_price is not None:
            return self.parameters.list_price
        return self.parameters.offer_price

    @property
    def total_cash_to_close(self) -> float:
        """Total cash the buyer needs: down payment + closing costs."""
        return self.down_payment + self.closing_costs.total
