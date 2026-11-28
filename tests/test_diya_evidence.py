"""Verify utility and equipment evidence from the fixture catalogue."""

import importlib.util
import unittest

from src.data import load_fixtures


class FixtureEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixtures = load_fixtures()

    @unittest.skipUnless(importlib.util.find_spec("src.obligations"), "Obligations module pending")
    def test_six_electricity_bills_verify_and_landlord_bill_is_excluded(self):
        from src import obligations

        if not hasattr(obligations, "verify_bills"):
            self.skipTest("Utility payee verification pending")
        f = self.fixtures
        checked = obligations.verify_bills(f.business_bills, f.roster).set_index("bill_id")
        self.assertEqual(int(checked["verified"].sum()), 6)
        self.assertTrue(checked.loc[checked["bill_type"] == "electricity", "verified"].all())
        self.assertFalse(checked.loc["B-S06-WATER", "verified"])

    @unittest.skipUnless(importlib.util.find_spec("src.collateral"), "Collateral module pending")
    def test_only_the_freezer_has_supported_ownership(self):
        from src.collateral import assess_assets

        f = self.fixtures
        register = assess_assets(f.asset_claims, f.asset_evidence).set_index("asset_id")
        self.assertEqual(register["verification_status"].to_dict(), {
            "A01": "supported_owned", "A02": "leased_or_third_party", "A03": "unverified",
        })
        self.assertEqual(register.loc["A01", "encumbrance_status"], "unknown")
