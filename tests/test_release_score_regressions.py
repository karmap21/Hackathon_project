"""Regressions for verified bill amounts and the score's exact observation dates."""
import unittest
from pathlib import Path

from fpdf import FPDF

from src.features import summarise_bills
from src.merchant_profile import assess_profile
from src.obligations import verify_bills


PACKS = Path(__file__).resolve().parents[1] / "data" / "live-demo"


def pdf_from_lines(lines):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=10)
    for text in lines:
        pdf.cell(0, 5, text, new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def commercial_bill(line):
    return pdf_from_lines(["Electricity bill | MEA", "Account holder: Niran K.", "Account type: Commercial", line])


def documents(profile):
    return {p.name: p.read_bytes() for p in (PACKS / profile).glob("*.pdf")}


class ScoreWindowTests(unittest.TestCase):
    def test_three_source_packs_match_independent_cashflow_calculation(self):
        # Calculated from the transaction and bill CSVs, independently of PDF parsing.
        # Scores count verified wages, each income stream judged on its own cycle (sales stay sales-only).
        expected = {
            "demo01": (184, 45030, 729),
            "demo02": (184, 65030, 640),
            "demo03": (86, 13420, None),
        }
        for profile, metrics in expected.items():
            with self.subTest(profile=profile):
                result = assess_profile(profile, documents(profile))
                self.assertEqual((result["summary"]["covered_days"], result["summary"]["sales_thb"],
                                  result["score"]), metrics)

    def test_exact_start_and_minimum_three_bills_in_real_assessment(self):
        files = documents("demo02")
        del files["phone-bill.pdf"]
        baseline = assess_profile("demo02", files)
        self.assertNotIn("bills", baseline["weights_used"])

        for day, counts in (("25/05/2026", False), ("26/05/2026", True)):
            with self.subTest(day=day):
                added = commercial_bill(f"Due {day} Paid {day} THB 480.00")
                result = assess_profile("demo02", {**files, "bill.pdf": added})
                self.assertEqual(result["summary"]["verified_bills_count"], 3)
                self.assertEqual("bills" in result["weights_used"], counts)
                if not counts:
                    self.assertEqual(result["score"], baseline["score"])

    def test_bill_with_unreadable_amount_cannot_influence_score(self):
        files = documents("demo02")
        del files["phone-bill.pdf"]
        baseline = assess_profile("demo02", files)
        added = commercial_bill("Due 01/10/2026 Paid 01/10/2026")
        result = assess_profile("demo02", {**files, "missing-amount.pdf": added})
        self.assertEqual(result["summary"]["verified_bills_count"], 2)
        self.assertEqual(result["score"], baseline["score"])
        self.assertNotIn("bills", result["weights_used"])

    def test_loan_and_own_transfer_from_a_customer_do_not_become_sales(self):
        lines = [
            "Bank statement | Bangkok Bank",
            "Account holder: Niran K.",
            "Statement period: 01/09/2026 - 25/11/2026",
            "Opening balance THB 1000.00", "Closing balance THB 1600.00",
            "01/09/2026 10:00 | PromptPay In | From: A*** | +100.00 | Bal 1100.00 | Note: purchase",
            "02/10/2026 10:00 | Loan | From: A*** | +200.00 | Bal 1300.00",
            "03/11/2026 10:00 | Own account | From: A*** | +300.00 | Bal 1600.00",
        ]
        result = assess_profile("demo02", {"shared-payer.pdf": pdf_from_lines(lines)})
        self.assertEqual(result["summary"]["sales_thb"], 100)
        self.assertEqual([row["classification"] for row in result["audit"]],
                         ["business_sale", "loan_received", "own_transfer"])

    def test_history_and_late_payment_cutoffs_are_inclusive(self):
        from datetime import date, timedelta

        from src.features import build_features
        from src.model import score_vendors

        end = date(2026, 11, 25)
        for days in (89, 90):
            with self.subTest(covered_days=days):
                start = end - timedelta(days=days - 1)
                sales = [dict(tx_id=str(i), vendor_id="X", date=(start + timedelta(days=i)).isoformat(),
                              amount=50, source_type="business_sale") for i in range(days)]
                _, features = build_features([{"vendor_id": "X"}], sales, [
                    {"vendor_id": "X", "coverage_start": start, "coverage_end": end}], end)
                score = score_vendors(None, features).iloc[0]
                self.assertEqual(bool(score["reasons"]), days == 90)
        for days, expected_credit in ((0, 1.0), (29, 0.5), (30, 0.0)):
            with self.subTest(lateness=days):
                due = date(2026, 9, 10)
                bill = {"vendor_id": "X", "period": "2026-09", "due_date": due, "paid_date": due + timedelta(days=days),
                        "account_matches_shop": True, "verified": True}
                summary = summarise_bills([bill], end).iloc[0]
                self.assertEqual(summary["bills_on_time_score"], expected_credit)

    def test_bill_flags_and_credit_are_evaluated_as_of_cutoff(self):
        base = dict(vendor_id="X", bill_type="electricity", amount_thb=100,
                    bill_id="a", period="2026-11", due_date="2026-11-20", paid_date="2027-01-01",
                    payee="MEA", verified="True", account_matches_shop="True")
        roster = [{"vendor_id": "X"}]
        self.assertFalse(verify_bills([{**base, "account_matches_shop": "False"}], roster).iloc[0]["verified"])
        for amount in (None, 0, -10, float("nan"), float("inf"), "unknown"):
            with self.subTest(amount=amount):
                self.assertFalse(verify_bills([{**base, "amount_thb": amount}], roster).iloc[0]["verified"])
        result = summarise_bills([base, {**base, "verified": "false"},
                                 {**base, "account_matches_shop": "false"}], "2026-11-25").iloc[0]
        self.assertEqual(result["bills_counted"], 1)
        self.assertEqual(result["bills_on_time_score"], 0.5)


if __name__ == "__main__":
    unittest.main()
