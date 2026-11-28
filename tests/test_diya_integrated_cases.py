"""Diya's acceptance checks for the assembled VendorCredit pipeline."""

import importlib.util
import unittest
from collections.abc import Mapping


def records(table):
    if hasattr(table, "to_dict"):
        return table.to_dict(orient="records")
    return table


@unittest.skipUnless(
    importlib.util.find_spec("src.pipeline"), "The shared pipeline has not landed"
)
class IntegratedFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.pipeline import load_demo

        demo = load_demo(seed=42, as_of="2026-10-31")
        cls.assessments = {row["vendor_id"]: row for row in records(demo.assessments)}
        cls.daily = records(demo.daily)
        cls.portfolio = demo.portfolio

    def test_review_cases_have_no_offered_exposure(self):
        for vendor_id in ("S02", "S08"):
            with self.subTest(vendor_id=vendor_id):
                row = self.assessments[vendor_id]
                self.assertEqual(row["status"], "manual_review")
                for field in ("principal_thb", "expected_loss_thb"):
                    value = row[field]
                    self.assertTrue(value is None or value == 0 or value != value)
        if isinstance(self.portfolio, Mapping) and "total_principal_thb" in self.portfolio:
            offered = sum(
                row["principal_thb"] for row in self.assessments.values()
                if row["status"] == "illustrative_offer"
            )
            self.assertAlmostEqual(self.portfolio["total_principal_thb"], offered)

    def test_missing_history_is_distinct_from_a_covered_closure(self):
        self.assertEqual(self.assessments["S03"]["status"], "insufficient_history")
        closed_sunday = next(
            row for row in self.daily
            if row["vendor_id"] == "S06" and str(row["date"])[:10] == "2026-05-03"
        )
        self.assertTrue(closed_sunday["covered"])
        self.assertEqual(closed_sunday["gross_receipts_thb"], 0)

    def test_fixed_prices_and_seasonal_dip_do_not_trigger_referral(self):
        for vendor_id in ("S05", "S10"):
            with self.subTest(vendor_id=vendor_id):
                self.assertNotEqual(self.assessments[vendor_id]["status"], "manual_review")

    def test_existing_business_loan_consumes_repayment_budget(self):
        repair_shop = self.assessments["S04"]
        self.assertEqual(repair_shop["status"], "no_offer")
        self.assertEqual(repair_shop["existing_repayments_thb"], 1500)
        self.assertEqual(repair_shop["available_budget_thb"], 0)
