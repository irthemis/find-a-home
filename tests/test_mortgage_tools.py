import unittest
from unittest.mock import patch

from mortgage_tools.rates import (
    calculate_compound_interest,
    calculate_monthly_payment,
    get_mortgage_principal,
    get_mortgage_rates,
    summarize_amortization,
)


class TestMortgageRates(unittest.TestCase):
    @patch("mortgage_tools.rates.requests.get")
    def test_get_mortgage_rates_success(self, mock_get):
        # Mocked API response
        mock_response = mock_get.return_value
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = {
            "results": [
                {"rate": 5.625, "year": "fifteen_year", "decrease": True},
                {"rate": 6.597, "year": "thirty_year", "decrease": True},
                {"rate": 6.5, "year": "twenty_year", "decrease": True},
            ]
        }
        result = get_mortgage_rates("NY")
        self.assertIn("results", result)
        self.assertEqual(len(result["results"]), 3)
        self.assertEqual(result["results"][0]["rate"], 5.625)
        self.assertEqual(result["results"][1]["year"], "thirty_year")
        self.assertTrue(result["results"][2]["decrease"])

    @patch("mortgage_tools.rates.requests.get")
    def test_get_mortgage_rates_http_error(self, mock_get):
        # Simulate HTTP error
        mock_response = mock_get.return_value
        mock_response.raise_for_status.side_effect = Exception("HTTP Error")
        with self.assertRaises(Exception):
            get_mortgage_rates("NY")

    def test_calculate_monthly_payment(self):
        payment = calculate_monthly_payment(100000, 6, 30)
        self.assertAlmostEqual(payment, 599.55, places=2)

    def test_calculate_compound_interest(self):
        schedule = calculate_compound_interest(1000, 12, 1)
        self.assertEqual(len(schedule), 12)
        total_paid = sum(row[0] for row in schedule)
        self.assertTrue(total_paid > 1000)

    def test_get_mortgage_principal(self):
        result = get_mortgage_principal(500000, 20)
        self.assertAlmostEqual(result["principal"], 400000)
        self.assertAlmostEqual(result["down_payment"], 100000)

    def test_summarize_amortization(self):
        schedule = calculate_compound_interest(1000, 12, 1)
        summary = summarize_amortization(schedule)
        self.assertIn("total_payment", summary)
        self.assertIn("total_interest", summary)
        self.assertIn("total_principal", summary)
        self.assertAlmostEqual(summary["total_principal"], 1000, places=2)
