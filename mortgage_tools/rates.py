import requests


def get_mortgage_rates(state="NY"):
    """Fetch current mortgage rates for a given state.
    state: two-letter state code (default is "NY")
    Returns: JSON response with mortgage rates
    """
    url = f"https://homeslice-public-api.vercel.app/rates?state={state}"
    response = requests.get(url)
    response.raise_for_status()
    return response.json()


def calculate_monthly_payment(principal, annual_rate, years):
    """
    Calculate the monthly mortgage payment.
    principal: loan amount
    annual_rate: annual interest rate as a percentage (e.g., 6.5 for 6.5%)
    years: loan term in years
    Returns: monthly payment amount
    """
    if annual_rate == 0:
        result = principal / (years * 12)
    else:
        monthly_rate = annual_rate / 100 / 12
        n_payments = years * 12
        result = (
            principal
            * (monthly_rate * (1 + monthly_rate) ** n_payments)
            / ((1 + monthly_rate) ** n_payments - 1)
        )
    return round(result, 2)


def calculate_compound_interest(principal, annual_rate, years):
    """
    Return amortization schedule as a list of tuples:
    (monthly payment, interest payment, principal payment) for each month.
    Assumes interest is paid first each month.
    principal: initial loan amount
    annual_rate: annual interest rate as a percentage (e.g., 6.5 for 6.5%)
    years: loan term in years
    Returns: list of (monthly_payment, interest_payment, principal_payment)
    """
    schedule = []
    n_payments = years * 12
    if annual_rate == 0:
        monthly_payment = round(principal / n_payments, 2)
        for _ in range(n_payments):
            schedule.append((monthly_payment, 0.00, monthly_payment))
        return schedule
    monthly_rate = annual_rate / 100 / 12
    monthly_payment = (
        principal
        * (monthly_rate * (1 + monthly_rate) ** n_payments)
        / ((1 + monthly_rate) ** n_payments - 1)
    )
    monthly_payment = round(monthly_payment, 2)
    remaining = principal
    for _ in range(n_payments):
        interest_payment = round(remaining * monthly_rate, 2)
        principal_payment = monthly_payment - interest_payment
        # Clamp last payment to avoid negative principal due to float error
        if principal_payment > remaining:
            principal_payment = remaining
            monthly_payment = interest_payment + principal_payment
        principal_payment = round(principal_payment, 2)
        schedule.append((monthly_payment, interest_payment, principal_payment))
        remaining -= principal_payment
        if remaining < 1e-8:
            break
    return schedule


def get_mortgage_principal(house_price, down_payment_percentage):
    """
    Calculate the mortgage principal based on house price and down payment percentage.
    house_price: total price of the house
    down_payment_percentage: percentage of the house price paid as down payment
    Returns: mortgage principal and down payment amount
    """
    down_payment = round(house_price * (down_payment_percentage / 100), 2)
    principal = round(house_price - down_payment, 2)
    return {"principal": principal, "down_payment": down_payment}


def summarize_amortization(schedule):
    """
    Given a schedule of (monthly_payment, interest_payment, principal_payment),
    return a dictionary with total_payment, total_interest, total_principal.
    """
    total_payment = round(sum(row[0] for row in schedule), 2)
    total_interest = round(sum(row[1] for row in schedule), 2)
    total_principal = round(sum(row[2] for row in schedule), 2)
    return {
        "total_payment": total_payment,
        "total_interest": total_interest,
        "total_principal": total_principal,
    }
