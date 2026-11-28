"""Regression checks at the PDF-to-assessment boundary used by the uploader."""
import io
import unittest
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from src.merchant_profile import assess_profile
from src.statement_reader import read_money_columns_text
from views.verify import check_pdf
from fpdf import FPDF


PACKS = Path(__file__).resolve().parents[1] / "data" / "live-demo"


def select_pages(reader, indexes):
    output = io.BytesIO()
    writer = PdfWriter()
    for i in indexes:
        writer.add_page(reader.pages[i])
    writer.write(output)
    return output.getvalue()


class UploadedStatementRegressionTests(unittest.TestCase):
    def test_monthly_exports_reproduce_full_statement(self):
        for key in ("demo01", "demo02", "demo03"):
            with self.subTest(key=key):
                folder = PACKS / key
                docs = {p.name: p.read_bytes() for p in folder.glob("*.pdf")}
                expected = assess_profile(key, docs)
                reader = PdfReader(io.BytesIO(docs.pop("personal-account-statement.pdf")))
                for i in range(len(reader.pages)):
                    docs[f"month-{i}.pdf"] = select_pages(reader, [i])
                split = assess_profile(key, docs)
                self.assertEqual(split["summary"], expected["summary"])
                self.assertEqual(split["score"], expected["score"])
                self.assertEqual(split["monthly_sales"], expected["monthly_sales"])
                self.assertTrue(all(d["status"] == "verified" for d in split["documents"]))

    def test_missing_page_cannot_supply_continuous_statement_coverage(self):
        reader = PdfReader(PACKS / "demo01" / "personal-account-statement.pdf")
        incomplete = select_pages(reader, [i for i in range(len(reader.pages)) if i != 2])
        result = assess_profile("demo01", {"statement.pdf": incomplete})
        self.assertIsNone(result["score"])
        self.assertEqual(result["sales"], [])
        self.assertTrue(result["review"]["review_required"])
        self.assertIn("gap", result["documents"][0]["reason"])

    def test_checks_include_all_pages_and_match_the_holder_field(self):
        pdf = FPDF()
        for i in range(21):
            pdf.add_page()
            pdf.set_font("Helvetica", size=12)
            for line in ("Business electricity bill", "MEA", "Account holder name: " +
                         ("Mali   S." if i < 20 else "Niran K."),
                         "Due 15/05/2026 Paid 15/05/2026 THB 510.00"):
                pdf.cell(0, 5, line, new_x="LMARGIN", new_y="NEXT")
        data = bytes(pdf.output())
        proof = check_pdf(data, "bill.pdf", "demo01")
        self.assertEqual(proof.status, "failed")
        valid = select_pages(PdfReader(io.BytesIO(data)), [0])
        self.assertEqual(check_pdf(valid, "bill.pdf", "demo01").status, "verified")

    def test_month_boundaries_dates_and_printed_totals_are_checked(self):
        reader = PdfReader(PACKS / "demo01" / "personal-account-statement.pdf")
        march = reader.pages[0].extract_text()
        april = reader.pages[1].extract_text()
        cases = (
            (march + "\n" + april.replace("14,930.00", "14,920.00", 1), "previous month's closing"),
            (march.replace("2026-03-04", "2026-03-40"), "outside its printed"),
            (march.replace("11,730.00", "11,740.00"), "money in total"),
        )
        for text, expected in cases:
            with self.subTest(expected=expected):
                parsed = read_money_columns_text(text, "DEMO01")
                self.assertFalse(parsed.trustworthy)
                self.assertIn(expected, " ".join(parsed.issues))


    def test_currency_amount_does_not_match_part_of_a_date_or_lose_its_sign(self):
        from views.verify import payments_in

        line = "Due 15.05.2026 Paid 15.05.2026"
        for suffix, expected in (("THB 710.00", 710.0), ("710.00 THB", 710.0),
                                 ("710.00", 710.0), ("THB -10.00", -10.0), ("", None)):
            with self.subTest(suffix=suffix):
                payment, = payments_in(line + " " + suffix)
                self.assertEqual(payment.amount, expected)

    def test_conflicting_rows_inside_one_bill_are_excluded_from_the_score(self):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", size=12)
        for line in ("Business electricity bill", "MEA", "Account holder: Mali S.",
                     "Due 15/11/2026 Paid 15/11/2026 THB 710.00",
                     "Due 15/11/2026 Paid 15/11/2026 THB 730.00"):
            pdf.cell(0, 5, line, new_x="LMARGIN", new_y="NEXT")
        result = assess_profile("demo01", {"bill.pdf": bytes(pdf.output())})
        self.assertEqual(result["summary"]["verified_bills_count"], 0)
        self.assertEqual(result["documents"][0]["status"], "failed")
        self.assertTrue(result["review"]["review_required"])
