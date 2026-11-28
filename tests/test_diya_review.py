"""Independent checks for referrals using Diya's fixture catalogue."""

import importlib.util
import unittest

from src.data import load_fixtures, river_inputs
from src.scenarios import AS_OF


@unittest.skipUnless(
    importlib.util.find_spec("src.review"), "The shared review module has not landed"
)
class FixtureReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.classify import classify_receipts
        from src.review import review_payments

        cls.fixtures = load_fixtures()

        def review(inflows, evidence, vendor_ids):
            roster = [row for row in cls.fixtures.roster if row["vendor_id"] in vendor_ids]
            coverage = [row for row in cls.fixtures.coverage if row["vendor_id"] in vendor_ids]
            trade = [row for row in cls.fixtures.trade_summaries if row["vendor_id"] in vendor_ids]
            accepted, audit = classify_receipts(inflows, evidence, roster, coverage)
            return review_payments(accepted, audit, trade, coverage, roster, AS_OF).set_index("vendor_id")

        ids = {"S02", "S05", "S10"}
        cls.shop_reviews = review(
            [row for row in cls.fixtures.raw_inflows if row["vendor_id"] in ids],
            [row for row in cls.fixtures.sale_evidence if row["vendor_id"] in ids],
            ids,
        )
        cls.river_reviews = {
            variant: review(*river_inputs(cls.fixtures, variant), {"S08"}).loc["S08"]
            for variant in ("clean", "ordinary_transfer", "mixed")
        }

    def test_concentration_and_surge_refer_mali(self):
        result = self.shop_reviews.loc["S02"]
        self.assertTrue(result["review_required"])
        self.assertAlmostEqual(result["top_business_buyer_share"], 0.65)
        self.assertGreater(result["final14_to_baseline_ratio"], 2)

    def test_fixed_prices_and_seasonal_dip_clear_review(self):
        self.assertFalse(self.shop_reviews.loc["S05", "review_required"])
        self.assertFalse(self.shop_reviews.loc["S10", "review_required"])

    def test_only_the_contradicted_claim_changes_rivers_review(self):
        self.assertFalse(self.river_reviews["clean"]["review_required"])
        self.assertFalse(self.river_reviews["ordinary_transfer"]["review_required"])
        self.assertTrue(self.river_reviews["mixed"]["review_required"])
