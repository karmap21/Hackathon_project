"""Rishabh's checks for review.py and seasonality.py."""
import math
import unittest

from src.classify import classify_receipts
from src.data import load_fixtures, river_inputs
from src.review import covered_daily, review_payments
from src.seasonality import FLAT, SEASONAL_PROFILES, low_season_index, monthly_index, profile_for

AS_OF = "2026-10-31"


def missing(value):
    return value is None or (isinstance(value, float) and math.isnan(value))


class SeededReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = data = load_fixtures(42)
        cls.accepted, cls.audit = classify_receipts(data.raw_inflows, data.sale_evidence,
                                                    roster=data.roster, coverage=data.coverage)
        cls.review = review_payments(cls.accepted, cls.audit, data.trade_summaries,
                                     data.coverage, data.roster, AS_OF).set_index("vendor_id")

    def test_one_row_per_rostered_shop(self):
        self.assertEqual(len(self.review), len(self.data.roster))
        self.assertFalse(self.review.index.duplicated().any())

    def test_only_mali_and_river_are_referred(self):
        flagged = sorted(self.review.index[self.review["review_required"]])
        self.assertEqual(flagged, ["S02", "S08"])

    def test_mali_concentration_and_surge(self):
        mali = self.review.loc["S02"]
        self.assertAlmostEqual(mali["top_business_buyer_share"], 0.65)
        self.assertGreater(mali["final14_to_baseline_ratio"], 2.0)
        self.assertGreaterEqual(mali["baseline_days"], 28)
        self.assertIn("65%", mali["review_reasons"][0])

    def test_river_conflict_is_the_only_reason(self):
        river = self.review.loc["S08"]
        self.assertEqual(river["conflicting_claims"], 1)
        self.assertEqual(len(river["review_reasons"]), 1)
        self.assertIn("฿3,000", river["review_reasons"][0])

    def test_fixed_prices_and_seasonal_dip_are_not_referred(self):
        for vendor_id in ("S05", "S10"):
            self.assertFalse(self.review.loc[vendor_id, "review_required"], vendor_id)
        self.assertLess(abs(self.review.loc["S10", "final14_to_baseline_ratio"] - 1), 0.1)

    def test_short_history_trend_is_unavailable_not_zero(self):
        noi = self.review.loc["S03"]
        self.assertTrue(missing(noi["final14_to_baseline_ratio"]))
        self.assertTrue(any("unavailable" in note for note in noi["measurement_notes"]))

    def test_river_variants(self):
        statuses = {}
        for variant in ("clean", "ordinary_transfer", "mixed"):
            accepted, audit = classify_receipts(*river_inputs(self.data, variant))
            row = review_payments(accepted, audit, self.data.trade_summaries, self.data.coverage,
                                  [r for r in self.data.roster if r["vendor_id"] == "S08"], AS_OF).iloc[0]
            statuses[variant] = row["review_required"]
        self.assertEqual(statuses, {"clean": False, "ordinary_transfer": False, "mixed": True})


class PatternFlagTests(unittest.TestCase):
    def test_gaming_flag_refers_the_shop(self):
        roster = [dict(vendor_id="W2", store_name="Test", stall_type="Market shop", district="X")]
        coverage = [dict(vendor_id="W2", coverage_start="2026-05-01", coverage_end=AS_OF)]
        flags = [dict(vendor_id="W2", flag="round_trip", counterparty_ref="FRIEND-1",
                      detail="฿78,000 of ฿78,000 received was sent back to the same account")]
        row = review_payments([], [], [], coverage, roster, AS_OF, pattern_flags=flags).iloc[0]
        self.assertTrue(row["review_required"])
        self.assertIn("sent back", row["review_reasons"][0])


class CoveredDailyTests(unittest.TestCase):
    def test_closures_are_zero_and_uncovered_days_absent(self):
        sales = [dict(tx_id="T1", vendor_id="V1", date="2026-05-02", amount=100.0, source_type="business_sale")]
        coverage = [dict(vendor_id="V1", coverage_start="2026-05-01", coverage_end="2026-05-03")]
        daily = covered_daily(sales, coverage, "2026-10-31")
        self.assertEqual(daily["date"].tolist(), ["2026-05-01", "2026-05-02", "2026-05-03"])
        self.assertEqual(daily["gross_receipts_thb"].tolist(), [0.0, 100.0, 0.0])

    def test_seeded_bakery_sunday_is_covered_zero(self):
        data = load_fixtures(42)
        accepted, _ = classify_receipts(data.raw_inflows, data.sale_evidence)
        daily = covered_daily(accepted, data.coverage, AS_OF)
        sunday = daily[(daily["vendor_id"] == "S06") & (daily["date"] == "2026-05-03")].iloc[0]
        self.assertEqual(sunday["gross_receipts_thb"], 0)


class ThresholdTests(unittest.TestCase):
    """A synthetic shop with a 3x surge, varying the buyer share."""

    def run_case(self, share, surge=3.0, stall_type="Market shop"):
        roster = [dict(vendor_id="V1", store_name="Test", stall_type=stall_type, district="X")]
        coverage = [dict(vendor_id="V1", coverage_start="2026-08-01", coverage_end=AS_OF)]
        sales = []
        for number, day in enumerate(covered_daily([], coverage, AS_OF)["date"]):
            amount = 100.0 * (surge if day >= "2026-10-18" else 1)
            sales.append(dict(tx_id=f"T{number}", vendor_id="V1", date=day, amount=amount,
                              source_type="business_sale"))
        trade = [dict(vendor_id="V1", top_business_buyer_share=share)]
        return review_payments(sales, [], trade, coverage, roster, AS_OF).iloc[0]

    def test_share_must_exceed_half(self):
        self.assertFalse(self.run_case(0.50)["review_required"])
        self.assertTrue(self.run_case(0.51)["review_required"])

    def test_surge_must_exceed_double(self):
        self.assertFalse(self.run_case(0.9, surge=2.0)["review_required"])
        self.assertTrue(self.run_case(0.9, surge=2.1)["review_required"])

    def test_missing_share_never_refers(self):
        row = self.run_case(None)
        self.assertFalse(row["review_required"])
        self.assertTrue(any("unavailable" in note for note in row["measurement_notes"]))


class SeasonalityTests(unittest.TestCase):
    def test_profiles_average_one(self):
        for stall_type, profile in SEASONAL_PROFILES.items():
            self.assertAlmostEqual(sum(profile) / 12, 1.0, places=9, msg=stall_type)

    def test_unknown_type_is_flat(self):
        self.assertEqual(profile_for("Spaceship repairs"), FLAT)
        self.assertEqual(low_season_index("Spaceship repairs"), 1.0)

    def test_rainy_season_is_lower_for_cold_drinks(self):
        self.assertLess(monthly_index("Juice", 9), monthly_index("Juice", 4))
        self.assertLess(low_season_index("Som tam"), 1.0)


if __name__ == "__main__":
    unittest.main()
