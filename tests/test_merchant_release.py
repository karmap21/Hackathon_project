"""Exercise the three bundled PDF packs through the same entry points as the demo."""
import csv
import io
import unittest
from collections import Counter
from pathlib import Path

from pypdf import PdfReader
from src.merchant_profile import assess_profile


ROOT = Path(__file__).resolve().parents[1]
PACKS = ROOT / "data" / "live-demo"
NAMES = {"demo01": "Mali", "demo02": "Niran", "demo03": "Pim"}


def documents(profile):
    return {p.name: p.read_bytes() for p in sorted((PACKS / profile).glob("*.pdf"))}


def register(profile, filename):
    with (PACKS / profile / filename).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def text_pdf(lines):
    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=10)
    for line in lines:
        pdf.cell(0, 5, line, new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


class MerchantReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = {profile: assess_profile(profile, documents(profile)) for profile in NAMES}

    def test_only_customer_receipts_reach_business_sales(self):
        for profile, result in self.results.items():
            with self.subTest(profile=profile):
                expected = Counter(
                    (row["date"], float(row["amount"]))
                    for row in register(profile, "account-transactions.csv")
                    if row["direction"] == "in" and row["counterparty_ref"].startswith("CUST-")
                )
                actual = Counter((row["date"], row["amount"]) for row in result["sales"])
                self.assertEqual(actual, expected)
                self.assertTrue(all(row["source_type"] == "business_sale" for row in result["sales"]))
                self.assertEqual(sum(result["monthly_sales"].values()), sum(amount * count for (_, amount), count in expected.items()))

    def test_verified_wages_and_collateral_flow_into_the_report(self):
        from views.merchant_ui import report_bytes, report_sections

        for profile, (total, kind) in {"demo01": (57600, "car"), "demo02": (50300, "house"),
                                       "demo03": (0, "motorbike")}.items():
            with self.subTest(profile=profile):
                result = self.results[profile]
                self.assertEqual(result["summary"]["verified_wages_thb"], total)
                incoming = sum(row["direction"] == "in" for row in result["audit"])
                self.assertEqual(incoming, len(result["sales"]) + len(result["wages"]) +
                                 result["summary"]["excluded_inflows_count"])
                wage_rows = [row for section in report_sections(result) if section.key == "wages" for row in section.rows]
                self.assertEqual(sum(row.amount for row in wage_rows), total)
                asset, = result["assets"]
                self.assertEqual((asset["asset_type"], asset["collateral_status"]), (kind, "eligible_pending_lien_check"))
                pdf = PdfReader(io.BytesIO(report_bytes(profile, result)))
                report = " ".join(page.extract_text() for page in pdf.pages)
                self.assertIn(kind, report)
                if total:
                    self.assertIn("Verified wages", report)
                    docs = documents(profile)
                    del docs["employer-letter.pdf"]
                    without_proof = assess_profile(profile, docs)
                    self.assertFalse(without_proof["wages"])
                    self.assertEqual(without_proof["monthly_sales"], result["monthly_sales"])
                    self.assertNotEqual(without_proof["score"], result["score"])

    def test_verified_bill_dates_and_amounts_match_each_source_register(self):
        for profile, result in self.results.items():
            with self.subTest(profile=profile):
                expected = register(profile, "bill-register.csv")
                actual = sorted((bill for bill in result["bills"] if bill["verified"]), key=lambda b: b["due_date"])
                self.assertEqual(len(actual), len(expected))
                for bill, reference in zip(actual, sorted(expected, key=lambda b: b["due_date"])):
                    self.assertEqual(bill["due_date"], reference["due_date"])
                    self.assertEqual(bill["paid_date"], reference["paid_date"] or None)
                    self.assertEqual(bill["amount_thb"], float(reference["amount_thb"]))
                    self.assertEqual(bill["on_time"], reference["status"] == "Paid in full on time")

    def test_short_history_is_unscored_and_two_long_histories_score(self):
        self.assertIsNone(self.results["demo03"]["score"])
        for profile in ("demo01", "demo02"):
            with self.subTest(profile=profile):
                result = self.results[profile]
                self.assertIn(result["score"], range(300, 851))
                self.assertTrue(result["reasons"])
                self.assertIn("bills", result["weights_used"])

    def test_uploading_another_persons_pack_cannot_generate_a_score(self):
        result = assess_profile("demo01", documents("demo02"))
        self.assertIsNone(result["score"])
        self.assertFalse(result["sales"])
        self.assertFalse([row for row in result["bills"] if row["verified"]])
        self.assertFalse(any(row["holder_match"] for row in result["documents"]))

    def test_duplicate_document_and_unrelated_upload_do_not_change_score(self):
        files = documents("demo01")
        files["another-copy.pdf"] = files["personal-account-statement.pdf"]
        files["foreign-electricity.pdf"] = documents("demo02")["electricity-bill.pdf"]
        result = assess_profile("demo01", files)
        original = self.results["demo01"]
        for key in ("score", "monthly_sales", "weights_used"):
            self.assertEqual(result[key], original[key], key)
        self.assertEqual(len(result["sales"]), len(original["sales"]))
        self.assertEqual(sum(b["verified"] for b in result["bills"]), sum(b["verified"] for b in original["bills"]))

    def test_collateral_is_valued_separately_from_the_business_score(self):
        files = documents("demo01")
        files["motorbike.pdf"] = text_pdf([
            "Vehicle registration | Department of Land Transport",
            "Registered owner: Mali S.", "Issued 01/10/2026", "Motorbike, 2 years old",
        ])
        result = assess_profile("demo01", files)
        self.assertEqual(result["score"], self.results["demo01"]["score"])
        asset = next(a for a in result["assets"] if a["asset_type"] == "motorbike")
        self.assertEqual(asset["asset_type"], "motorbike")
        self.assertGreater(asset["estimated_value_thb"], 0)
        # Registered in the applicant's own name: counts as owned (sole trader), lien left to the lender
        self.assertEqual(asset["collateral_status"], "eligible_pending_lien_check")
        self.assertGreater(asset["lendable_value_thb"], 0)

    def test_collateral_in_someone_elses_name_does_not_count(self):
        files = documents("demo01")
        files["motorbike.pdf"] = text_pdf([
            "Vehicle registration | Department of Land Transport",
            "Registered owner: Somchai J.", "Issued 01/10/2026", "Motorbike, 2 years old",
        ])
        result = assess_profile("demo01", files)
        self.assertFalse(any(a["asset_type"] == "motorbike" for a in result["assets"]))

    def test_household_bill_and_conflicting_copies_do_not_count(self):
        base = ["Electricity bill | MEA", "Account holder: Mali S."]
        payment = "Due 15/10/2026 Paid 14/10/2026 THB 480.00"
        for line in ("Account type: Residential", "Not for business use", "Contact our business office"):
            with self.subTest(label=line):
                result = assess_profile("demo01", {"bill.pdf": text_pdf([*base, line, payment])})
                self.assertEqual(result["summary"]["verified_bills_count"], 0)
                self.assertIsNone(result["score"])
        commercial = [*base, "Account type: Commercial"]
        first = text_pdf([*commercial, payment])
        files = {"bill.pdf": first}
        self.assertEqual(assess_profile("demo01", files)["summary"]["verified_bills_count"], 1)
        files["other-version.pdf"] = text_pdf([*commercial, payment.replace("14/10", "18/10")])
        result = assess_profile("demo01", files)
        self.assertEqual(result["summary"]["verified_bills_count"], 0)
        self.assertTrue(result["review"]["review_required"])
        self.assertTrue(all(doc["status"] == "failed" for doc in result["documents"]))

    def test_inconsistent_statement_is_referred_and_yields_no_sales(self):
        files = {"statement.pdf": text_pdf([
            "Personal account statement | Bangkok Bank", "Account holder: Mali S.",
            "01 Sep 2026 to 25 Nov 2026 | THB", "OPENING BALANCE", "100.00",
            "CLOSING BALANCE", "160.00", "DATE DESCRIPTION MONEY IN MONEY OUT BALANCE",
            "2026-09-02 PromptPay transfer 10.00 110.00",
            "2026-10-02 PromptPay transfer 20.00 130.00",
            "2026-11-02 PromptPay transfer 30.00 161.00",
        ])}
        result = assess_profile("demo01", files)
        self.assertFalse(result["sales"])
        self.assertIsNone(result["score"])
        self.assertTrue(result["review"]["review_required"])

    def test_pdf_matches_report_preview_for_each_profile(self):
        from views.merchant_ui import report_bytes, report_sections
        from views.ledger import summary

        for profile, result in self.results.items():
            with self.subTest(profile=profile):
                total = sum(row["amount"] for row in result["sales"])
                self.assertEqual(summary(report_sections(result))["sales_total"], total)
                reader = PdfReader(io.BytesIO(report_bytes(profile, result)))
                text = "\n".join(page.extract_text() for page in reader.pages)
                self.assertIn(NAMES[profile], text)
                self.assertIn(f"{total:,.0f}", text)
                if result["score"] is not None:
                    self.assertRegex(text, rf"\b{result['score']}\b")
                self.assertNotIn("PERSONAL-0", text)
                self.assertNotIn("CUST-", text)


class MerchantAppTests(unittest.TestCase):
    def test_each_profile_can_open_its_downloadable_report(self):
        from streamlit.testing.v1 import AppTest

        for profile in NAMES:
            with self.subTest(profile=profile):
                app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
                app.query_params.update({"persona": profile, "tab": "Report"})
                app.run()
                self.assertFalse(app.exception, [e.message for e in app.exception])
                self.assertEqual(app.session_state["persona"], profile)
                self.assertTrue(app.get("download_button"))

    def test_upload_and_profile_switch_keep_accounts_separate(self):
        from streamlit.testing.v1 import AppTest

        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
        app.query_params.update({"persona": "demo01", "tab": "Evidence"})
        app.run()
        first_score = app.session_state["portfolios"]["demo01"]["result"]["score"]
        foreign_bill = documents("demo02")["electricity-bill.pdf"]
        app.file_uploader(key="upload-demo01").set_value([("other.pdf", foreign_bill, "application/pdf")]).run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        first = app.session_state["portfolios"]["demo01"]["result"]
        self.assertEqual(first["score"], first_score)
        rejected, = (row for row in first["documents"] if row["filename"] == "other.pdf")
        self.assertFalse(rejected["holder_match"])
        self.assertIn("failed", rejected["status"])
        app.selectbox(key="persona").set_value("demo02").run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        second = app.session_state["portfolios"]["demo02"]["result"]
        self.assertNotIn("other.pdf", [row["filename"] for row in second["documents"]])
        app.segmented_control(key="tab").set_value("Report").run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        self.assertTrue(app.download_button(key="dl-statement"))
        self.assertIn("bank-choice", [s.key for s in app.selectbox])
