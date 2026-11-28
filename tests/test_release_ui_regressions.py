import io
import unittest
from pathlib import Path

from fpdf import FPDF
from pypdf import PdfReader
from streamlit.testing.v1 import AppTest

from src.merchant_profile import assess_profile
from views.merchant_ui import report_bytes


ROOT = Path(__file__).resolve().parents[1]


def make_pdf(*lines):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    for line in lines:
        pdf.cell(0, 6, line, new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def pdf_text(result):
    pdf = PdfReader(io.BytesIO(report_bytes("demo01", result)))
    return "\n".join(page.extract_text() for page in pdf.pages)


class UploadAndReportTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
        self.app.query_params.update({"persona": "demo01", "tab": "Evidence"})
        self.app.run()

    def assessment(self):
        self.assertFalse(self.app.exception, [err.message for err in self.app.exception])
        return self.app.session_state["portfolios"]["demo01"]["result"]

    def select_files(self, *files):
        self.app.file_uploader(key="upload-demo01").set_value(list(files)).run()
        return self.assessment()

    def test_existing_session_reassesses_its_documents_after_upgrade(self):
        state = self.app.session_state["portfolios"]["demo01"]
        state.pop("samples")
        state["result"]["score"] = 123
        self.app.run()
        self.assertEqual(self.assessment()["score"], 729)

    def test_removing_wrong_holder_replacement_restores_original_statement(self):
        filename = "personal-account-statement.pdf"
        foreign = (ROOT / "data/live-demo/demo02" / filename).read_bytes()
        self.assertIsNone(self.select_files((filename, foreign, "application/pdf"))["score"])
        self.assertFalse(any('<div class="vc-evidence-examples">' in item.value for item in self.app.markdown))
        restored = self.select_files()
        self.assertEqual(restored["score"], 729)
        self.assertIn("729 / 850", pdf_text(restored))

    def test_uploaded_statement_reaches_report_with_business_receipts_only(self):
        statement = make_pdf(
            "Personal account statement | Bangkok Bank", "Account holder: Mali S.",
            "01 Aug 2026 to 25 Nov 2026 | THB", "OPENING BALANCE", "100.00",
            "CLOSING BALANCE", "8601.75", "DATE DESCRIPTION MONEY IN MONEY OUT BALANCE",
            "2026-08-05 PromptPay transfer 10.25 110.25",
            "2026-09-02 Family gift 400.00 510.25",
            "2026-09-05 PromptPay transfer 20.50 530.75",
            "2026-10-05 PromptPay transfer 30.25 561.00",
            "2026-11-01 Loan disbursement 8000.00 8561.00",
            "2026-11-05 PromptPay transfer 40.75 8601.75")
        result = self.select_files(("personal-account-statement.pdf", statement, "application/pdf"))
        self.assertEqual(result["summary"]["sales_count"], 4)
        self.assertEqual(result["summary"]["sales_thb"], 101.75)
        self.assertEqual(result["summary"]["excluded_inflows_count"], 2)
        cards, = [item.value for item in self.app.markdown if '<div class="vc-evidence-examples">' in item.value]
        for expected in ("฿40.75", "฿400", "Customer payment", "Personal transfer", "personal-account-statement.pdf"):
            self.assertIn(expected, cards)
        self.assertTrue(all(row["source_document"] == "personal-account-statement.pdf" for row in result["audit"]))
        self.assertIsNotNone(result["score"])
        self.app.segmented_control(key="tab").set_value("Report").run()
        self.assertTrue(any("101.75" in item.value for item in self.app.markdown))
        exported = pdf_text(self.assessment())
        self.assertIn("101.75", exported)
        self.assertIn(f"{result['score']} / 850", exported)
        self.assertNotIn("8,000", exported)

    def test_late_bill_recalculates_report_and_can_be_removed_after_navigation(self):
        bill = make_pdf("Electricity bill | MEA", "Account holder: Mali S.", "Account type: Commercial",
                        "Due 15/10/2026 Paid 19/11/2026 THB 480.75")
        scored = self.select_files(("october-electricity.pdf", bill, "application/pdf"))
        self.assertEqual(scored["score"], 688)
        self.assertEqual(scored["summary"]["verified_bills_count"], 4)
        self.app.segmented_control(key="tab").set_value("Report").run()
        self.assertTrue(any("688 / 850" in item.value for item in self.app.markdown))
        self.assertTrue(self.app.download_button(key="dl-statement"))
        exported = pdf_text(self.assessment())
        self.assertIn("688 / 850", exported)
        self.assertIn("480.75", exported)
        self.app.segmented_control(key="tab").set_value("Evidence").run()
        self.app.button(key="remove-demo01-october-electricity.pdf").click().run()
        restored = self.assessment()
        self.assertEqual(restored["score"], 729)
        self.assertEqual(restored["summary"]["verified_bills_count"], 3)
        self.assertNotIn("480.75", pdf_text(restored))


class AssetOnlyReportTests(unittest.TestCase):
    def test_show_collateral_without_inventing_sales_or_bill_coverage(self):
        document = make_pdf("Vehicle registration | Department of Land Transport",
                            "Registered owner: Mali S.", "Issued 01/10/2026", "Motorbike, 2 years old")
        result = assess_profile("demo01", {"registration.pdf": document})
        self.assertEqual(len(result["assets"]), 1)
        exported = pdf_text(result)
        self.assertIn("Collateral estimates", exported)
        self.assertNotIn("Evidence months:", exported)
        self.assertNotIn("No evidence added", exported)


class ProfileAndSettingsTests(unittest.TestCase):
    def test_profile_card_uses_current_assessment_even_without_collateral(self):
        for key in ("demo01", "demo02", "demo03"):
            with self.subTest(key=key):
                app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
                app.query_params.update({"persona": key, "tab": "Profile"})
                app.run()
                self.assertFalse(app.exception, [err.message for err in app.exception])
                result = app.session_state["portfolios"][key]["result"]
                card, = [m.value for m in app.markdown if '<section class="vc-report-card">' in m.value]
                expected = f'Credit score {result["score"]} / 850' if result["score"] is not None else "Not yet scored"
                self.assertIn(expected, card)
                self.assertTrue(app.download_button(key="dl-statement"))
