"""Employer fallback coverage for the three PDF upload examples."""
import csv
import importlib.util
import unittest
from pathlib import Path

DEMO_ROOT = Path(__file__).resolve().parents[1] / "data" / "live-demo"


@unittest.skipUnless(
    importlib.util.find_spec("src.statement_reader"),
    "PDF statement reader is not available in this checkout yet",
)
class LiveDemoWageTests(unittest.TestCase):
    def check_pdf(self, folder, vendor_id, label=None, expected_wages=0):
        from src.mixed_accounts import classify_mixed_account, payers_to_confirm
        from src.statement_reader import read_statement

        pack = DEMO_ROOT / folder
        result = read_statement((pack / "personal-account-statement.pdf").read_bytes(), vendor_id)
        self.assertGreater(len(result.transactions), 0)
        self.assertIsNotNone(result.period_end)
        fallback = pack / "declared-counterparties.csv"
        declarations = []
        if label is not None:
            with fallback.open(newline="", encoding="utf-8") as handle:
                declarations = list(csv.DictReader(handle))
        else:
            self.assertFalse(fallback.exists())

        for records in (None, declarations):
            with self.subTest(fallback=records is not None):
                income, _, _, counterparties, _ = classify_mixed_account(
                    result.transactions, records, as_of=result.period_end
                )
                wages = income.loc[income["source_type"] == "wage_income", "amount"]
                if not records:
                    self.assertTrue(wages.empty)
                self.assertEqual(wages.sum(), expected_wages if records else 0)
                expected_labels = [label] if label and records is None else []
                self.assertEqual([row["label"] for row in payers_to_confirm(counterparties)], expected_labels)

    def test_mali(self):
        self.check_pdf("demo01", "DEMO01", "Salary", 57_600)

    def test_niran(self):
        self.check_pdf("demo02", "DEMO02", "Paid contract shift", 50_300)

    def test_pim(self):
        self.check_pdf("demo03", "DEMO03")
