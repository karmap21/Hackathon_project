"""Yash's checks for features.py and model.py.

Run from the repo root:  python -m unittest tests.test_yash_scoring -v
"""

import importlib.util
import math
import unittest
from datetime import date, timedelta

import pandas as pd

from src.classify import classify_receipts
from src.data import load_fixtures, river_inputs
from src.features import build_daily, build_features, summarise_bills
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


def adi_bill(vendor_id, bill_id, bill_type, due, paid, verified=True, matches=True):
    """One row in the shape of Adi's views/verify.bill_rows() output."""
    return dict(vendor_id=vendor_id, bill_id=bill_id, bill_type=bill_type, period=due[:7], due_date=due,
                paid_date=paid, amount_thb=950.0, payee="MEA", account_matches_shop=matches,
                evidence_ref=f"{bill_id}.pdf", verified=verified,
                on_time=paid is not None and paid <= due, days_late=None)


def s06_verified_bills():
    """Dao's bakery as Adi's app would report it: six electricity bills (July and Sept 4 days late)
    and a water bill whose proof checks out but is in the landlord's name."""
    rows = [adi_bill("S06", f"elec-2026-{m:02d}-1", "electricity", f"2026-{m:02d}-20",
                     f"2026-{m:02d}-{24 if m in (7, 9) else 18}") for m in range(5, 11)]
    rows.append(adi_bill("S06", "water-2026-10-1", "water", "2026-10-20", "2026-10-18", matches=False))
    return rows


class BillTimeliness(unittest.TestCase):
    def bill(self, due, paid, verified=True, matches=True, n=[0]):
        n[0] += 1
        return adi_bill("X01", f"B{n[0]}", "electricity", due, paid, verified, matches)

    def test_credit_rules(self):
        bills = [self.bill("2026-05-20", "2026-05-20"),   # on time -> 1
                 self.bill("2026-06-20", "2026-07-10"),   # 20 days late -> 0.5
                 self.bill("2026-07-20", "2026-08-25"),   # 36 days late -> 0
                 self.bill("2026-10-20", None),           # unpaid, 11 days overdue, recent -> 0.5 x2
                 self.bill("2026-11-20", None),           # not yet due -> skipped
                 self.bill("2026-05-20", "2026-05-01", verified=False),  # proof failed -> skipped
                 self.bill("2026-06-20", "2026-06-01", matches=False)]   # not in the shop's name -> skipped
        row = summarise_bills(bills, AS_OF).iloc[0]
        self.assertEqual(row["bills_counted"], 4)
        self.assertEqual((row["bills_on_time"], row["bills_late_minor"], row["bills_late_major"]), (1, 2, 1))
        self.assertAlmostEqual(row["bills_on_time_score"], (1 + 0.5 + 0 + 0.5 * 2) / 5)

    def test_no_bills_gives_empty_summary(self):
        self.assertTrue(summarise_bills(None, AS_OF).empty)
        self.assertTrue(summarise_bills([], AS_OF).empty)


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
        with self.assertRaises(ValueError):  # only Rishabh's verified-employer label is accepted
            build_daily(shop(), sales_rows("X01", [(date(2026, 6, 1), 100)], "salary"), cov, AS_OF)
        daily = build_daily(shop(), sales_rows("X01", [(date(2026, 6, 1), 100)], "wage_income"), cov, AS_OF)
        self.assertEqual(daily["gross_receipts_thb"].sum(), 100)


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

    def test_monthly_verified_wage_is_regular(self):
        cov = [dict(vendor_id="W01", coverage_start="2026-05-01", coverage_end=AS_OF)]
        pay = [(date(2026, m, 25), 9_000) for m in range(5, 11)]
        rows = sales_rows("W01", pay, "wage_income")
        _, f = build_features(shop("W01", "Delivery rider"), rows, cov, AS_OF)
        row = f.iloc[0]
        self.assertEqual(row["cycle"], "monthly")
        self.assertEqual(row["period_coverage"], 1.0)
        self.assertAlmostEqual(row["period_variation"], 0.0)
        s = score_vendors(None, f).iloc[0]
        self.assertEqual(s["regularity_points"], 100)
        self.assertIn("full months", s["reasons"][0])

    def test_wage_and_sales_are_each_judged_on_their_own_cycle(self):
        """Steady daily sales plus a steady monthly wage must read as regular, not as spiky weeks."""
        cov = [dict(vendor_id="M01", coverage_start="2026-05-01", coverage_end=AS_OF)]
        sales = every_day(date(2026, 5, 1), date(2026, 10, 31), amount=200)
        wages = [(date(2026, m, 24), 6_400) for m in range(5, 11)]
        rows = sales_rows("M01", sales) + [
            dict(tx_id=f"W{i}", vendor_id="M01", date=d.isoformat(), amount=a, source_type="wage_income")
            for i, (d, a) in enumerate(wages)]
        _, f = build_features(shop("M01"), rows, cov, AS_OF)
        row = f.iloc[0]
        self.assertEqual(row["cycle"], "mixed")
        streams = {p["stream"]: p for p in row["income_streams"]}
        self.assertEqual(streams["business_sale"]["cycle"], "weekly")
        self.assertEqual(streams["wage_income"]["cycle"], "monthly")
        self.assertAlmostEqual(row["period_coverage"], 1.0)
        self.assertAlmostEqual(row["period_variation"], 0.0)
        s = score_vendors(None, f).iloc[0]
        self.assertEqual(s["regularity_points"], 100)
        self.assertIn("judged on its own cycle", s["reasons"][0])
        self.assertIn("verified wages in 6 of 6 full months", s["reasons"][0].lower())

    def test_single_stream_shop_is_unchanged_by_stream_split(self):
        cov = [dict(vendor_id="X01", coverage_start="2026-05-01", coverage_end=AS_OF)]
        rows = sales_rows("X01", every_day(date(2026, 5, 1), date(2026, 10, 31), skip=lambda d: d.weekday() == 6))
        _, f = build_features(shop(), rows, cov, AS_OF)
        row = f.iloc[0]
        self.assertEqual(row["cycle"], "weekly")
        self.assertEqual(len(row["income_streams"]), 1)
        self.assertEqual(row["income_streams"][0]["share"], 1.0)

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
        cls.bills = s06_verified_bills()
        cls.scores = score_vendors(None, cls.features, cls.bills).set_index("vendor_id")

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
        # weights May-Jul 1, Aug-Oct 2; July and Sept half credit -> 7.5 / 9
        self.assertAlmostEqual(s06["bills_points"], 100 * 7.5 / 9)
        self.assertIn("4 of 6 verified shop bills", s06["reasons"][1])
        self.assertIn("2 under 30 days late", s06["reasons"][1])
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


if __name__ == "__main__":
    unittest.main()
