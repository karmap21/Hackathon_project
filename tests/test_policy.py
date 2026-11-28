"""Rishabh's checks for policy.py, obligations.py and seasonal receipts.

Yash's scorer has not landed, so these tests use placeholder scores. The loan
rules do not depend on how the score was made.
"""
import unittest

from src.classify import classify_receipts
from src.data import load_fixtures
from src.obligations import assess_obligations, verify_bills
from src.policy import (affordable_principal, assess_offers, band_for, money, monthly_payment,
                        summarise_portfolio)
from src.review import covered_daily, review_payments
from src.seasonality import seasonal_receipts

AS_OF = "2026-10-31"


def placeholder_scores(ids, score=780, pd_demo=0.04, none_for=("S03",)):
    return [dict(vendor_id=v, score=None if v in none_for else score,
                 pd_demo=None if v in none_for else pd_demo) for v in ids]


class Pipeline:
    """Runs Rishabh's modules end to end on the seeded fixtures."""

    def __init__(self):
        d = self.data = load_fixtures(42)
        self.ids = list(d.scenario_ids)
        accepted, audit = classify_receipts(d.raw_inflows, d.sale_evidence, roster=d.roster, coverage=d.coverage)
        self.reviews = review_payments(accepted, audit, d.trade_summaries, d.coverage, d.roster, AS_OF)
        self.seasonal = seasonal_receipts(covered_daily(accepted, d.coverage, AS_OF), d.roster)
        self.obligations = assess_obligations(d.business_bills, d.business_liabilities, d.roster, AS_OF)
        self.applications = [a for a in d.applications if a["vendor_id"] in self.ids]

    def run(self, scores):
        return assess_offers(None, scores, self.reviews, self.obligations, self.seasonal, self.applications)


class SeededPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pipe = Pipeline()
        cls.out = cls.pipe.run(placeholder_scores(cls.pipe.ids)).set_index("vendor_id")

    def test_somchai_gets_the_worked_example(self):
        somchai = self.out.loc["S01"]
        self.assertEqual(somchai["status"], "illustrative_offer")
        self.assertEqual(somchai["band"], "A")
        self.assertEqual(somchai["principal_thb"], 12000)
        self.assertEqual(somchai["payment_thb"], 1066.19)
        self.assertEqual(somchai["expected_loss_thb"], 240.0)  # 0.04 x 12,000 x 50%

    def test_statuses(self):
        expected = {"S02": "manual_review", "S03": "insufficient_history", "S04": "no_offer",
                    "S05": "illustrative_offer", "S08": "manual_review", "S10": "illustrative_offer"}
        for vendor_id, status in expected.items():
            self.assertEqual(self.out.loc[vendor_id, "status"], status, vendor_id)

    def test_repair_shop_loan_uses_whole_budget(self):
        lek = self.out.loc["S04"]
        self.assertEqual(lek["existing_repayments_thb"], 1500)
        self.assertEqual(lek["available_budget_thb"], 0)
        self.assertTrue(lek["principal_thb"] is None or lek["principal_thb"] != lek["principal_thb"])
        self.assertIn("1,500", lek["decision_reasons"][0])

    def test_kanya_refinance(self):
        kanya = self.out.loc["S10"]
        self.assertEqual(kanya["released_repayment_thb"], 2500)
        self.assertEqual(kanya["available_budget_thb"], 1500)
        self.assertEqual(kanya["principal_thb"], 10000)
        self.assertEqual(kanya["payment_thb"], 888.49)
        self.assertEqual(kanya["monthly_saving_thb"], 1611.51)
        self.assertLess(kanya["low_season_monthly_receipts_thb"], kanya["monthly_receipts_thb"])

    def test_review_and_short_history_have_no_terms(self):
        for vendor_id in ("S02", "S03", "S04", "S08"):
            row = self.out.loc[vendor_id]
            for field in ("principal_thb", "payment_thb", "expected_loss_thb"):
                value = row[field]
                self.assertTrue(value is None or value != value, f"{vendor_id} {field}")
            self.assertTrue(row["next_step"])

    def test_portfolio_counts_only_offers(self):
        portfolio = summarise_portfolio(self.out.reset_index(), self.pipe.ids)
        offers = self.out[self.out["status"] == "illustrative_offer"]
        self.assertEqual(portfolio["applicants"], len(self.pipe.ids))
        self.assertAlmostEqual(portfolio["total_principal_thb"], offers["principal_thb"].sum())
        self.assertAlmostEqual(portfolio["expected_loss_thb"], offers["expected_loss_thb"].sum())
        self.assertEqual(portfolio["counts_by_status"]["manual_review"], 2)

    def test_flagged_high_scorer_still_reviewed(self):
        out = self.pipe.run(placeholder_scores(self.pipe.ids, score=850)).set_index("vendor_id")
        self.assertEqual(out.loc["S02", "status"], "manual_review")

    def test_band_d_gets_no_offer(self):
        out = self.pipe.run(placeholder_scores(self.pipe.ids, score=500)).set_index("vendor_id")
        self.assertEqual(out.loc["S01", "status"], "no_offer")


class ObligationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = load_fixtures(42)
        cls.obl = assess_obligations(d.business_bills, d.business_liabilities, d.roster, AS_OF).set_index("vendor_id")

    def test_bakery_bills(self):
        # Dao's six electricity bills verify once they name MEA. The landlord's water bill never does.
        dao = self.obl.loc["S06"]
        has_payee = all(bill.get("payee") for bill in load_fixtures(42).business_bills
                        if bill["bill_type"] == "electricity")
        self.assertEqual(dao["bills_supplied"], 7)
        self.assertEqual(dao["bills_verified"], 6 if has_payee else 0)
        self.assertEqual(dao["bills_rejected"], 1 if has_payee else 7)
        self.assertTrue(any("not in the shop's name" in note for note in dao["obligation_notes"]))

    def test_no_bills(self):
        somchai = self.obl.loc["S01"]
        self.assertEqual(somchai["bills_supplied"], 0)
        self.assertIn("No business bills supplied", somchai["obligation_notes"])

    def test_declared_informal_loan_counts(self):
        kanya = self.obl.loc["S10"]
        self.assertEqual(kanya["existing_repayments_thb"], 2500)
        self.assertEqual(kanya["informal_debt_thb"], 10000)


class BillPayeeTests(unittest.TestCase):
    ROSTER = [dict(vendor_id="BKK", district="Bang Rak"), dict(vendor_id="CNX", province="Chiang Mai"),
              dict(vendor_id="UNK", district="Demo district")]

    def check(self, vendor, bill_type, payee, matches=True):
        bill = dict(vendor_id=vendor, bill_id="B1", bill_type=bill_type, period="2026-10",
                    due_date="2026-10-20", paid_date="2026-10-18", amount_thb=500, payee=payee,
                    account_matches_shop=matches)
        return verify_bills([bill], self.ROSTER).iloc[0]

    def test_any_area_accepts_either_utility(self):
        # Live demo: no area check, so MEA and PEA both pass anywhere.
        for vendor in ("BKK", "CNX", "UNK"):
            self.assertTrue(self.check(vendor, "electricity", "MEA")["verified"], vendor)
            self.assertTrue(self.check(vendor, "electricity", "PEA")["verified"], vendor)
            self.assertTrue(self.check(vendor, "water", "MWA")["verified"], vendor)
        self.assertTrue(self.check("BKK", "electricity", "การไฟฟ้านครหลวง")["verified"])
        self.assertTrue(self.check("CNX", "water", "Provincial Waterworks Authority")["verified"])

    def test_wrong_kind_of_utility_fails(self):
        self.assertFalse(self.check("BKK", "electricity", "MWA")["verified"])
        self.assertFalse(self.check("BKK", "water", "การไฟฟ้า")["verified"])

    def test_non_utility_payee_fails(self):
        row = self.check("BKK", "electricity", "Somchai Personal")
        self.assertEqual(row["payee_check"], "fail")

    def test_missing_payee_and_wrong_name(self):
        self.assertEqual(self.check("BKK", "water", None)["payee_check"], "missing")
        self.assertFalse(self.check("BKK", "water", "MWA", matches=False)["verified"])

    def test_stall_rent_is_recorded_not_checked(self):
        row = self.check("BKK", "stall_rent", "Market office")
        self.assertEqual(row["payee_check"], "not_applicable")
        self.assertTrue(row["verified"])

    def test_short_names_from_adis_reader(self):
        self.assertTrue(self.check("BKK", "electricity", "Metropolitan Electricity")["verified"])
        self.assertTrue(self.check("CNX", "water", "Provincial Waterworks")["verified"])

    def test_generic_thai_issuer_passes(self):
        self.assertTrue(self.check("BKK", "water", "การประปา")["verified"])
        self.assertTrue(self.check("BKK", "electricity", "การไฟฟ้า")["verified"])

    def test_phone_bill_needs_a_mobile_operator(self):
        self.assertTrue(self.check("BKK", "phone", "AIS")["verified"])
        self.assertTrue(self.check("BKK", "phone", "True Move H")["verified"])
        self.assertFalse(self.check("BKK", "phone", "Somchai's cousin")["verified"])

    def test_same_bill_uploaded_twice_does_not_crash(self):
        # Live demo: duplicates are kept (no removal), but repeated IDs must not crash the app.
        bill = dict(vendor_id="BKK", bill_id="elec-2026-10-1", bill_type="electricity", period="2026-10",
                    due_date="2026-10-20", paid_date="2026-10-18", amount_thb=500, payee="MEA",
                    account_matches_shop=True)
        checked = verify_bills([bill, dict(bill)], self.ROSTER)
        self.assertEqual(len(checked), 2)
        self.assertFalse(checked["bill_id"].duplicated().any())

    def test_dates_are_passed_through_for_yash(self):
        row = self.check("BKK", "electricity", "MEA")
        self.assertEqual((row["due_date"], row["paid_date"]), ("2026-10-20", "2026-10-18"))


class MathTests(unittest.TestCase):
    def test_worked_payment_to_the_satang(self):
        self.assertEqual(money(monthly_payment(12000, 0.12, 12)), 1066.19)

    def test_affordable_principal_inverts_payment(self):
        principal = affordable_principal(1500, 0.15, 12)
        self.assertAlmostEqual(monthly_payment(principal, 0.15, 12), 1500, places=6)

    def test_zero_rate(self):
        self.assertEqual(monthly_payment(1200, 0.0, 12), 100)
        self.assertEqual(affordable_principal(100, 0.0, 12), 1200)

    def test_band_edges(self):
        for score, band in ((549, "D"), (550, "C"), (649, "C"), (650, "B"), (749, "B"), (750, "A")):
            self.assertEqual(band_for(score)[0], band, score)


if __name__ == "__main__":
    unittest.main()
