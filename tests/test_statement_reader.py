"""Rishabh's checks: statement PDF -> transactions -> business vs personal."""
import unittest
from pathlib import Path

from src.data import load_mixed_account_fixture
from src.mixed_accounts import classify_mixed_account
from src.statement_reader import counterparty_ref, read_statement, read_statement_text
from tools.sample_statement import build_statement_pdf

SAMPLE = Path(__file__).resolve().parent.parent / "data" / "samples" / "SAMPLE_statement_S11.pdf"


def totals(income):
    return income.groupby("source_type")["amount"].sum().round(2).to_dict()


class RoundTripTests(unittest.TestCase):
    """Reading the PDF must give the same answer as classifying Diya's fixture directly."""

    @classmethod
    def setUpClass(cls):
        cls.fixture = load_mixed_account_fixture(include_employer_controls=True)
        cls.result = read_statement(SAMPLE.read_bytes(), "S11")
        # declarations refer to counterparties by the same masked name the bank prints
        from tools.sample_statement import masked_party
        kinds = {r["counterparty_ref"]: r["counterparty_kind"] for r in cls.fixture.account_transactions}
        cls.declared = [dict(d, counterparty_ref=counterparty_ref("S11", masked_party(d["counterparty_ref"],
                                                                                     kinds[d["counterparty_ref"]])))
                        for d in cls.fixture.declared_counterparties]

    def test_every_transaction_is_read_and_balances_check_out(self):
        self.assertEqual(len(self.result.transactions), len(self.fixture.account_transactions))
        self.assertTrue(self.result.trustworthy, self.result.issues)
        self.assertEqual((self.result.period_start, self.result.period_end), ("2026-05-01", "2026-10-31"))
        self.assertEqual(self.result.issuer, "Sample Bank (fictional)")

    def test_same_classification_as_the_fixture(self):
        from_pdf = classify_mixed_account(self.result.transactions, self.declared)
        direct = classify_mixed_account(self.fixture.account_transactions, self.fixture.declared_counterparties)
        self.assertEqual(totals(from_pdf[0]), totals(direct[0]))
        self.assertEqual(totals(from_pdf[1]), totals(direct[1]))
        self.assertEqual(sorted(from_pdf[4]["flag"]), sorted(direct[4]["flag"]))
        self.assertEqual(totals(from_pdf[0]), {"business_sale": 33180.0, "wage_income": 1500.0})

    def test_no_names_survive(self):
        for row in self.result.transactions:
            self.assertTrue(row["counterparty_ref"].startswith("CP-"))
            self.assertNotIn("***", " ".join(str(v) for v in row.values()))


class TamperTests(unittest.TestCase):
    def test_edited_amount_breaks_the_balance_chain(self):
        result = read_statement(build_statement_pdf(tamper_row=10), "S11")
        self.assertFalse(result.trustworthy)
        self.assertIn("may have been edited", " ".join(result.issues))

    def test_unreadable_line_is_counted_not_guessed(self):
        text = ("Opening balance THB 100.00\n"
                "01/05/2569 08:00 | PromptPay In | From: MS A B*** x1 | +50.00 | Bal 150.00\n"
                "02/05/2569 smudged line\n"
                "Closing balance THB 150.00")
        result = read_statement_text(text, "V1")
        self.assertEqual((len(result.transactions), result.unread_lines), (1, 1))
        self.assertFalse(result.trustworthy)

    def test_thai_types_and_buddhist_years(self):
        text = ("Opening balance THB 0.00\n"
                "05/06/2569 09:10 | ชำระค่าไฟฟ้า | To: MEA x1 | -500.00 | Bal -500.00\n"
                "06/06/2569 09:10 | โอนเงิน | From: นาย ก*** x2 | +900.00 | Bal 400.00")
        rows = read_statement_text(text, "V1").transactions
        self.assertEqual([(r["date"], r["counterparty_kind"], r["direction"]) for r in rows],
                         [("2026-06-05", "biller", "out"), ("2026-06-06", "personal", "in")])

    def test_not_a_pdf(self):
        with self.assertRaises(ValueError):
            read_statement(b"hello", "V1")


MONEY_COLUMNS = """Personal account statement
01 Sep 2026 to 30 Sep 2026  |  THB
OPENING BALANCE
1,000.00
CLOSING BALANCE
1,060.00
DATE DESCRIPTION MONEY IN MONEY OUT BALANCE
2026-09-02 PromptPay transfer 150.00 1,150.00
2026-09-03 PromptPay transfer 150.00 1,300.00
2026-09-05 Stock and supplies 300.00 1,000.00
2026-09-09 Family gift 100.00 1,100.00
2026-09-18 Move between own accounts 40.00 1,060.00
"""


class MoneyColumnsLayoutTests(unittest.TestCase):
    """Diya's live-demo statement layout: one amount per line, direction from the balance."""

    def test_direction_from_balance_and_kinds(self):
        from src.statement_reader import read_any_statement_text
        result = read_any_statement_text(MONEY_COLUMNS, "V1")
        self.assertTrue(result.trustworthy, result.issues)
        rows = result.transactions
        self.assertEqual([r["direction"] for r in rows], ["in", "in", "out", "in", "out"])
        self.assertEqual([r["counterparty_kind"] for r in rows],
                         ["personal", "personal", "merchant", "personal", "own_account"])
        # two anonymous PromptPay transfers are two different payers
        self.assertNotEqual(rows[0]["counterparty_ref"], rows[1]["counterparty_ref"])
        self.assertEqual((result.period_start, result.period_end), ("2026-09-01", "2026-09-30"))

    def test_edited_amount_is_caught(self):
        from src.statement_reader import read_any_statement_text
        result = read_any_statement_text(MONEY_COLUMNS.replace("300.00 1,000.00", "900.00 1,000.00"), "V1")
        self.assertFalse(result.trustworthy)

    def test_classifies_like_the_csv(self):
        from src.statement_reader import read_any_statement_text
        income, expenses, audit, _, _ = classify_mixed_account(
            read_any_statement_text(MONEY_COLUMNS, "V1").transactions, [])
        self.assertEqual(income["amount"].sum(), 300)               # the two customer transfers
        self.assertEqual(expenses["amount"].sum(), 300)             # stock and supplies
        self.assertIn("personal_transfer", set(audit["classification"]))  # the family gift


LIVE_DEMO = Path(__file__).resolve().parent.parent / "data" / "live-demo"


@unittest.skipUnless((LIVE_DEMO / "demo01" / "personal-account-statement.pdf").exists(),
                     "Diya's live-demo packs are not on this branch yet")
class LiveDemoPackTests(unittest.TestCase):
    def test_pdf_matches_diyas_csv(self):
        import pandas as pd
        for name in ("demo01", "demo02", "demo03"):
            folder = LIVE_DEMO / name
            result = read_statement((folder / "personal-account-statement.pdf").read_bytes(), name.upper())
            csv = pd.read_csv(folder / "account-transactions.csv")
            self.assertTrue(result.trustworthy, (name, result.issues))
            self.assertEqual([r["date"] for r in result.transactions], csv["date"].tolist(), name)
            self.assertEqual([r["direction"] for r in result.transactions], csv["direction"].tolist(), name)
            self.assertEqual([r["amount"] for r in result.transactions], csv["amount"].astype(float).tolist(), name)


if __name__ == "__main__":
    unittest.main()
