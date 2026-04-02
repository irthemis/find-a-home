"""Mortgage financial calculation utilities and rate fetching."""

import os
from dataclasses import dataclass

import requests
from dotenv import load_dotenv

from mortgage_tools.types import (
    AmortizationEntry,
    AmortizationTotals,
    MortgagePrincipal,
)

load_dotenv()

API_NINJAS_URL = "https://api.api-ninjas.com/v1/mortgagerate"


@dataclass(frozen=True)
class MortgageRates:
    """Current national mortgage rates.

    Attributes:
        thirty_year_fixed: 30-year fixed rate as a percentage.
        fifteen_year_fixed: 15-year fixed rate as a percentage.
        week: ISO date string for the rate week (e.g. "2026-03-26").
    """

    thirty_year_fixed: float
    fifteen_year_fixed: float
    week: str


def get_mortgage_rates() -> MortgageRates:
    """Fetch current national mortgage rates from api-ninjas.

    Requires an ``API_KEY`` environment variable (from ``.env`` or shell).

    Returns:
        A ``MortgageRates`` with the current 30-year and 15-year fixed rates.

    Raises:
        AssertionError: If ``API_KEY`` is not set.
    """
    api_key = os.environ.get("API_KEY")
    assert api_key, (
        "API_KEY environment variable is not set. Create a .env file with your api-ninjas.com key — see README."
    )

    response = requests.get(
        API_NINJAS_URL,
        headers={"X-Api-Key": api_key},
        timeout=10,
    )
    response.raise_for_status()

    data = response.json()
    assert isinstance(data, list), f"Unexpected API response type: {data}"
    assert len(data) > 0, "API returned an empty rate list"

    current = data[0]["data"]
    return MortgageRates(
        thirty_year_fixed=float(current["frm_30"]),
        fifteen_year_fixed=float(current["frm_15"]),
        week=current["week"],
    )


def calculate_monthly_payment(principal: float, annual_rate: float, years: int) -> float:
    """Calculate the fixed monthly mortgage payment.

    Args:
        principal: Loan amount in dollars.
        annual_rate: Annual interest rate as a percentage (e.g. 6.5 for 6.5%).
        years: Loan term in years.

    Returns:
        Monthly payment amount, rounded to two decimal places.
    """
    if annual_rate == 0:
        return round(principal / (years * 12), 2)

    monthly_rate = annual_rate / 100 / 12
    number_of_payments = years * 12
    result = (
        principal
        * (monthly_rate * (1 + monthly_rate) ** number_of_payments)
        / ((1 + monthly_rate) ** number_of_payments - 1)
    )
    return round(result, 2)


def calculate_amortization_schedule(principal: float, annual_rate: float, years: int) -> list[AmortizationEntry]:
    """Build a month-by-month amortization schedule.

    Args:
        principal: Initial loan amount in dollars.
        annual_rate: Annual interest rate as a percentage (e.g. 6.5 for 6.5%).
        years: Loan term in years.

    Returns:
        One ``AmortizationEntry`` per month with payment, interest, and
        principal portions.
    """
    number_of_payments = years * 12

    if annual_rate == 0:
        monthly_payment = round(principal / number_of_payments, 2)
        return [AmortizationEntry(monthly_payment, 0.00, monthly_payment) for _ in range(number_of_payments)]

    monthly_rate = annual_rate / 100 / 12
    monthly_payment = round(
        principal
        * (monthly_rate * (1 + monthly_rate) ** number_of_payments)
        / ((1 + monthly_rate) ** number_of_payments - 1),
        2,
    )

    schedule: list[AmortizationEntry] = []
    remaining = principal
    for _ in range(number_of_payments):
        interest_payment = round(remaining * monthly_rate, 2)
        principal_payment = monthly_payment - interest_payment
        current_monthly = monthly_payment

        # Clamp last payment to avoid negative principal from float error
        if principal_payment > remaining:
            principal_payment = remaining
            current_monthly = interest_payment + principal_payment

        principal_payment = round(principal_payment, 2)
        schedule.append(AmortizationEntry(current_monthly, interest_payment, principal_payment))
        remaining -= principal_payment
        if remaining < 1e-8:
            break

    return schedule


def get_mortgage_principal(house_price: float, down_payment_percentage: float) -> MortgagePrincipal:
    """Compute the mortgage principal and down payment from a house price.

    Args:
        house_price: Total purchase price of the home in dollars.
        down_payment_percentage: Percentage of price paid as down payment
            (e.g. 20 for 20%).

    Returns:
        A ``MortgagePrincipal`` with the computed principal and down payment.
    """
    down_payment = round(house_price * (down_payment_percentage / 100), 2)
    principal = round(house_price - down_payment, 2)
    return MortgagePrincipal(principal=principal, down_payment=down_payment)


def summarize_amortization(
    schedule: list[AmortizationEntry],
) -> AmortizationTotals:
    """Compute aggregate totals from an amortization schedule.

    Args:
        schedule: List of ``AmortizationEntry`` tuples from
            ``calculate_amortization_schedule``.

    Returns:
        An ``AmortizationTotals`` with summed payment, interest, and principal.
    """
    total_payment = round(sum(entry.monthly_payment for entry in schedule), 2)
    total_interest = round(sum(entry.interest_payment for entry in schedule), 2)
    total_principal = round(sum(entry.principal_payment for entry in schedule), 2)
    return AmortizationTotals(
        total_payment=total_payment,
        total_interest=total_interest,
        total_principal=total_principal,
    )
