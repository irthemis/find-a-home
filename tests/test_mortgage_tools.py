from unittest.mock import MagicMock, patch

import pytest

from mortgage_tools.rates import (
    MortgageRates,
    calculate_amortization_schedule,
    calculate_monthly_payment,
    get_mortgage_principal,
    get_mortgage_rates,
    summarize_amortization,
)


@patch("mortgage_tools.rates.requests.get")
@patch.dict("os.environ", {"API_KEY": "test-key"})
def test_get_mortgage_rates_success(mock_get: MagicMock) -> None:
    mock_response = mock_get.return_value
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = [
        {
            "week": "current",
            "data": {"frm_30": "6.38", "frm_15": "5.75", "week": "2026-03-26"},
        }
    ]
    result = get_mortgage_rates()
    assert isinstance(result, MortgageRates)
    assert result.thirty_year_fixed == pytest.approx(6.38)
    assert result.fifteen_year_fixed == pytest.approx(5.75)
    assert result.week == "2026-03-26"

    mock_get.assert_called_once_with(
        "https://api.api-ninjas.com/v1/mortgagerate",
        headers={"X-Api-Key": "test-key"},
        timeout=10,
    )


@patch("mortgage_tools.rates.requests.get")
@patch.dict("os.environ", {"API_KEY": "test-key"})
def test_get_mortgage_rates_http_error(mock_get: MagicMock) -> None:
    mock_response = mock_get.return_value
    mock_response.raise_for_status.side_effect = RuntimeError("HTTP Error")
    with pytest.raises(RuntimeError):
        get_mortgage_rates()


@patch.dict("os.environ", {}, clear=True)
def test_get_mortgage_rates_missing_api_key() -> None:
    with pytest.raises(AssertionError, match="API_KEY"):
        get_mortgage_rates()


def test_calculate_monthly_payment() -> None:
    payment = calculate_monthly_payment(100000, 6, 30)
    assert payment == pytest.approx(599.55, abs=0.01)


def test_calculate_amortization_schedule() -> None:
    schedule = calculate_amortization_schedule(1000, 12, 1)
    assert len(schedule) == 12
    total_paid = sum(entry.monthly_payment for entry in schedule)
    assert total_paid > 1000


def test_get_mortgage_principal() -> None:
    result = get_mortgage_principal(500000, 20)
    assert result.principal == pytest.approx(400000)
    assert result.down_payment == pytest.approx(100000)


def test_summarize_amortization() -> None:
    schedule = calculate_amortization_schedule(1000, 12, 1)
    summary = summarize_amortization(schedule)
    assert isinstance(summary.total_payment, float)
    assert isinstance(summary.total_interest, float)
    assert isinstance(summary.total_principal, float)
    assert summary.total_principal == pytest.approx(1000, abs=0.01)
