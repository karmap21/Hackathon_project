"""Yash's checks for features.py, model.py and asset_valuation.py.

Run from the repo root:  python -m unittest tests.test_yash_scoring -v
"""

import importlib.util
import math
import unittest
from datetime import date, timedelta

import pandas as pd

from src.asset_valuation import estimate_asset_values, estimate_value
from src.classify import classify_receipts
from src.data import load_fixtures, river_inputs
from src.features import build_daily, build_features
from src.model import (DEFAULT_SCORECARD, combine, linear_points, score_from_total,
                       score_vendors, train_model)

AS_OF = "2026-10-31"


def shop(vendor_id="X01", stall_type="Noodles"):
    return [dict(vendor_id=vendor_id, store_name="Test shop", stall_type=stall_type, district="Test")]


def sales_rows(vendor_id, days_and_amounts, source_type="business_sale"):
    return [dict(tx_id=f"{vendor_id}-{i}", vendor_id=vendor_id, date=d.isoformat(), amount=a,
                 source_type=source_type) for i, (d, a) in enumerate(days_and_amounts)]


def every_day(start, end, amount=100, skip=lambda d: False):
    out, d = [], start
    while d <= end:
        if not skip(d):
            out.append((d, amount))
        d += timedelta(days=1)
    return out


class PointsMaths(unittest.TestCase):
    def test_linear_points_ruler(self):
        self.assertEqual(linear_points(90, 90, 365), 0)
        self.assertEqual(linear_points(365, 90, 365), 100)
        self.assertAlmostEqual(linear_points(184, 90, 365), 100 * 94 / 275)
        self.assertEqual(linear_points(500, 90, 365), 100)   # capped
        self.assertEqual(linear_points(10, 90, 365), 0)      # capped
        self.assertAlmostEqual(linear_points(0.15, 1.0, 0.0), 85)  # flipped ruler: less variation is better
        self.assertTrue(math.isnan(linear_points(None, 0, 1)))

    def test_worked_example_from_the_doc(self):
        total, used = combine({"regularity": 92.5, "bills": 100, "history": 34}, DEFAULT_SCORECARD.weights)
        self.assertAlmostEqual(total, 83.05)
        score, pd_demo = score_from_total(total)
        self.assertEqual(score, 757)
        self.assertEqual(score, round(850 - 550 * pd_demo))

    def test_missing_factor_is_dropped_and_weights_rescaled(self):
        total, used = combine({"regularity": 100, "bills": float("nan"), "history": 0}, DEFAULT_SCORECARD.weights)
        self.assertAlmostEqual(sum(used.values()), 1)
        self.assertNotIn("bills", used)
        self.assertAlmostEqual(total, 100 * 0.5 / 0.7)

    def test_score_range(self):
        self.assertEqual(score_from_total(0)[0], 300)
        self.assertEqual(score_from_total(100)[0], 850)


class DailyHistory(unittest.TestCase):
    def test_covered_zero_days_are_zero_and_uncovered_days_unknown(self):
        start = date(2026, 8, 1)
        cov = [dict(vendor_id="X01", coverage_start=start.isoformat(), coverage_end=AS_OF)]
        daily = build_daily(shop(), sales_rows("X01", [(date(2026, 8, 3), 100)]), cov, AS_OF)
        by_day = daily.set_index("date")
        self.assertTrue(math.isnan(by_day.loc["2026-07-31", "gross_receipts_thb"]))
        self.assertEqual(by_day.loc["2026-08-02", "gross_receipts_thb"], 0)
        self.assertEqual(by_day.loc["2026-08-03", "gross_receipts_thb"], 100)
        self.assertEqual(len(daily), 184)  # one row per window day

    def test_bad_inputs_are_rejected(self):
        cov = [dict(vendor_id="X01", coverage_start="2026-05-01", coverage_end=AS_OF)]
        dup = sales_rows("X01", [(date(2026, 6, 1), 100)]) * 2
        with self.assertRaises(ValueError):
            build_daily(shop(), dup, cov, AS_OF)
        with self.assertRaises(ValueError):
            build_daily(shop(), sales_rows("ZZZ", [(date(2026, 6, 1), 100)]), cov, AS_OF)
        with self.assertRaises(ValueError):  # salaries are outside the product boundary
            build_daily(shop(), sales_rows("X01", [(date(2026, 6, 1), 100)], "salary"), cov, AS_OF)


class CycleAwareRegularity(unittest.TestCase):
    def test_weekly_closure_is_not_irregular(self):
        cov = [dict(vendor_id="X01", coverage_start="2026-05-01", coverage_end=AS_OF)]
        rows = sales_rows("X01", every_day(date(2026, 5, 1), date(2026, 10, 31), skip=lambda d: d.weekday() == 6))
        _, f = build_features(shop(), rows, cov, AS_OF)
        row = f.iloc[0]
        self.assertEqual(row["cycle"], "weekly")
        self.assertEqual(row["period_coverage"], 1.0)
        self.assertAlmostEqual(row["period_variation"], 0.0)

    def test_farmer_paid_twice_a_year_is_regular(self):
        cov = [dict(vendor_id="F01", coverage_start="2025-11-01", coverage_end=AS_OF)]
        rows = sales_rows("F01", [(date(2026, 1, 15), 100_000), (date(2026, 7, 14), 90_000)], "harvest_payment")
        _, f = build_features(shop("F01", "Farm"), rows, cov, AS_OF, months=12)
        row = f.iloc[0]
        self.assertEqual(row["cycle"], "payment")
        self.assertEqual(row["period_coverage"], 1.0)
        self.assertTrue(row["history_sufficient"])
        s = score_vendors(None, f).iloc[0]
        self.assertGreaterEqual(s["regularity_points"], 90)
        self.assertIn("expected payments arrived", s["reasons"][0])

    @unittest.skipUnless(importlib.util.find_spec("src.seasonality"), "Rishabh's seasonality.py not merged yet")
    def test_expected_seasonal_dip_is_not_irregular(self):
        fx = load_fixtures(42)
        acc, _ = classify_receipts(fx.raw_inflows, fx.sale_evidence, fx.roster, fx.coverage)
        _, f = build_features(fx.roster, acc, fx.coverage, AS_OF)
        self.assertLess(f.set_index("vendor_id").loc["S10", "period_variation"], 0.05)


class DemoShops(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fx = load_fixtures(42)
        acc, _ = classify_receipts(cls.fx.raw_inflows, cls.fx.sale_evidence, cls.fx.roster, cls.fx.coverage)
        cls.daily, cls.features = build_features(cls.fx.roster, acc, cls.fx.coverage, AS_OF)
        cls.obligations = pd.DataFrame([dict(vendor_id="S06", bills_counted=6, bills_on_time=4,
                                             bills_on_time_share=4 / 6, bills_period="2026-05 to 2026-10")])
        cls.scores = score_vendors(None, cls.features, cls.obligations).set_index("vendor_id")

    def test_one_row_per_rostered_shop(self):
        self.assertEqual(len(self.scores), len(self.fx.roster))
        self.assertEqual(len(self.features), len(self.fx.roster))

    def test_short_history_is_unscored(self):
        s03 = self.scores.loc["S03"]
        self.assertTrue(pd.isna(s03["score"]))
        self.assertTrue(math.isnan(s03["pd_demo"]))
        self.assertEqual(s03["reasons"], [])

    def test_scored_shops_have_three_reasons_and_valid_scores(self):
        for vendor_id in ("S01", "S02", "S04", "S05", "S06", "S08", "S09", "S10"):
            row = self.scores.loc[vendor_id]
            self.assertTrue(300 <= row["score"] <= 850, vendor_id)
            self.assertEqual(len(row["reasons"]), 3, vendor_id)

    def test_bills_move_the_score(self):
        s06 = self.scores.loc["S06"]
        self.assertAlmostEqual(s06["bills_points"], 100 * 4 / 6)
        self.assertIn("4 of 6 shop bills", s06["reasons"][1])
        no_bills = score_vendors(None, self.features).set_index("vendor_id").loc["S06"]
        self.assertNotEqual(no_bills["score"], s06["score"])

    def test_river_tea_shop_clean_and_mixed_score_identically(self):
        results = {}
        for variant in ("clean", "mixed"):
            inflows, evidence = river_inputs(self.fx, variant)
            roster = [r for r in self.fx.roster if r["vendor_id"] == "S08"]
            cov = [r for r in self.fx.coverage if r["vendor_id"] == "S08"]
            acc, _ = classify_receipts(inflows, evidence, roster, cov)
            _, f = build_features(roster, acc, cov, AS_OF)
            row = score_vendors(None, f).iloc[0]
            results[variant] = (row["score"], row["pd_demo"], row["reasons"])
        self.assertEqual(results["clean"], results["mixed"])

    def test_evaluation_excludes_demo_cases(self):
        card, metrics = train_model(self.features, self.fx.training_labels, seed=42)
        self.assertEqual(metrics["n_evaluated"] + metrics["n_unscorable"], 500)
        self.assertTrue(0 < metrics["auc_vs_synthetic_labels"] < 1)
        self.assertIn("Synthetic", metrics["data_label"])


class AssetValues(unittest.TestCase):
    def test_depreciation_and_floor(self):
        self.assertEqual(estimate_value("Freezer", 0)[0], 15_000)
        self.assertAlmostEqual(estimate_value("Freezer", 3.5)[0], 7_500)
        self.assertEqual(estimate_value("Freezer", 20)[0], 3_000)  # never below 20%
        self.assertIsNone(estimate_value("Spaceship")[0])

    def test_only_supported_assets_are_valued(self):
        register = [
            dict(asset_id="A01", asset_type="Freezer", verification_status="supported_owned", acquired_year=2024),
            dict(asset_id="A02", asset_type="Oven", verification_status="leased_or_third_party"),
            dict(asset_id="A03", asset_type="Mixer", verification_status="unverified"),
        ]
        out = estimate_asset_values(register, AS_OF).set_index("asset_id")
        self.assertAlmostEqual(out.loc["A01", "estimated_value_thb"], round(15_000 * (1 - 2 / 7), 2))
        self.assertTrue(pd.isna(out.loc["A02", "estimated_value_thb"]))
        self.assertTrue(pd.isna(out.loc["A03", "estimated_value_thb"]))
        self.assertIn("not an appraisal", out.loc["A01", "value_basis"])


if __name__ == "__main__":
    unittest.main()
