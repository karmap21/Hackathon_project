import importlib.util
import unittest

from src.data import load_fixtures, load_mixed_account_fixture


class MixedAccountFixtureTests(unittest.TestCase):
    def test_personal_qr_fixture_does_not_overlap_merchant_settlements(self):
        fixture = load_mixed_account_fixture()
        self.assertEqual(fixture, load_mixed_account_fixture())
        vendor_ids = {row["vendor_id"] for row in fixture.roster}
        self.assertTrue(vendor_ids.isdisjoint(row["vendor_id"] for row in load_fixtures().raw_inflows))
        self.assertNotIn("employer", {row["declared_role"] for row in fixture.declared_counterparties})
        self.assertEqual(len(fixture.account_transactions), len({row["tx_id"] for row in fixture.account_transactions}))

    @unittest.skipUnless(importlib.util.find_spec("src.mixed_accounts"), "Mixed-account classifier pending")
    def test_classifier_keeps_sales_and_supplier_expenses(self):
        from src.mixed_accounts import classify_mixed_account

        fixture = load_mixed_account_fixture()
        income, expenses, audit, _, flags = classify_mixed_account(
            fixture.account_transactions, fixture.declared_counterparties
        )
        self.assertEqual(set(income["source_type"]), {"business_sale"})
        self.assertEqual(set(expenses["source_type"]), {"supplier_purchase"})
        self.assertEqual(set(audit.loc[audit["counterparty_ref"].isin(
            ["CP-FAMILY", "CP-OWN", "CP-LENDER"]
        ), "classification"]), {"personal_transfer", "own_transfer", "loan_received"})
        self.assertTrue(flags.empty)

    @unittest.skipUnless(importlib.util.find_spec("src.mixed_accounts"), "Mixed-account classifier pending")
    def test_separate_employer_controls_detect_round_trip(self):
        from src.mixed_accounts import classify_mixed_account

        fixture = load_mixed_account_fixture(include_employer_controls=True)
        income, _, audit, _, flags = classify_mixed_account(
            fixture.account_transactions, fixture.declared_counterparties
        )
        self.assertEqual(income.loc[income["source_type"] == "wage_income", "amount"].sum(), 1500)
        round_trip_ids = set(audit.loc[audit["counterparty_ref"] == "CP-ROUNDTRIP", "tx_id"])
        self.assertTrue(round_trip_ids.isdisjoint(income["tx_id"]))
        self.assertIn("round_trip", set(flags.loc[flags["counterparty_ref"] == "CP-ROUNDTRIP", "flag"]))
