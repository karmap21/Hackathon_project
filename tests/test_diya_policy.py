"""Check obligation and exposure arithmetic with explicit synthetic model inputs."""

import importlib.util
import unittest

from src.data import load_fixtures
from src.scenarios import AS_OF


@unittest.skipUnless(
    all(importlib.util.find_spec(f"src.{module}") for module in ("obligations", "policy")),
    "The shared obligations or policy module has not landed",
)
class FixturePolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.obligations import assess_obligations
        from src.policy import assess_offers, summarise_portfolio

        fixtures = load_fixtures()
        vendors = ("S01", "S04", "S06", "S08", "S10")
        roster = [row for row in fixtures.roster if row["vendor_id"] in vendors]
        coverage = [row for row in fixtures.coverage if row["vendor_id"] in vendors]
        applications = [row for row in fixtures.applications if row["vendor_id"] in vendors]
        obligations = assess_obligations(
            fixtures.business_bills, fixtures.business_liabilities, roster, AS_OF, coverage
        )
        features = [dict(vendor_id=vendor_id, history_sufficient=True) for vendor_id in vendors]
        scores = [dict(vendor_id=vendor_id, score=780, pd_demo=0.10) for vendor_id in vendors]
        reviews = [dict(vendor_id="S08", review_required=True, review_reasons=["Conflicting evidence"])]
        season = [
            dict(vendor_id=vendor_id, monthly_receipts_thb=30000,
                 low_season_monthly_receipts_thb=24000, covered_days=184)
            for vendor_id in vendors
        ]
        assessments = assess_offers(features, scores, reviews, obligations, season, applications)
        cls.rows = assessments.set_index("vendor_id")
        cls.portfolio = summarise_portfolio(assessments, ("S01", "S08"))

    def test_current_obligation_and_refinance(self):
        existing = self.rows.loc["S04"]
        self.assertEqual(existing["existing_repayments_thb"], 1500)
        self.assertEqual(existing["available_budget_thb"], 0)
        self.assertEqual(existing["status"], "no_offer")
        refinance = self.rows.loc["S10"]
        self.assertEqual(refinance["status"], "illustrative_offer")
        self.assertEqual(refinance["refinanced_payment_thb"], 2500)
        self.assertEqual(refinance["available_budget_thb"], 1500)
        self.assertEqual(refinance["principal_thb"], 10000)

    def test_only_shop_bills_count(self):
        bakery = self.rows.loc["S06"]
        if "bills_verified" in bakery:
            self.assertEqual(bakery["bills_verified"], 6)
            self.assertEqual(bakery["bills_rejected"], 1)
        else:
            self.assertEqual(bakery["bills_counted"], 6)
            self.assertAlmostEqual(bakery["bills_on_time_share"], 4 / 6, places=3)

    def test_worked_offer_and_review_exposure(self):
        offer = self.rows.loc["S01"]
        self.assertEqual(offer["status"], "illustrative_offer")
        self.assertEqual(offer["payment_thb"], 1066.19)
        self.assertEqual(offer["expected_loss_thb"], 600)
        self.assertEqual(self.rows.loc["S08", "status"], "manual_review")
        self.assertEqual(self.portfolio["total_principal_thb"], 12000)
        self.assertEqual(self.portfolio["expected_loss_thb"], 600)
