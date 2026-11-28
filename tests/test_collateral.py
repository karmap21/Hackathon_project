"""Rishabh's checks for collateral.py (asset estimates and eligibility)."""
import unittest

from src.collateral import assess_assets, collateral_summary, estimate_value
from src.data import load_fixtures


def claim(asset_id, asset_type, vendor="V1", owned=True, **details):
    return dict(vendor_id=vendor, asset_id=asset_id, asset_type=asset_type,
                ownership_claim="owned" if owned else "leased", evidence_ref=f"DOC-{asset_id}", **details)


def doc(asset_id, kind="ownership_document", vendor="V1", lien="unknown"):
    return dict(vendor_id=vendor, asset_id=asset_id, evidence_ref=f"DOC-{asset_id}",
                evidence_type=kind, encumbrance_status=lien)


class EstimateTests(unittest.TestCase):
    def test_house_from_square_feet(self):
        # 2,400 sq ft = 223 m2. New build 223 x 15,000 = 3.34m; 10 years old -> 80%.
        value, basis, _ = estimate_value(dict(asset_type="House", size_sqft=2400, age_years=10))
        self.assertAlmostEqual(value, 2400 / 10.7639 * 15000 * 0.80, places=0)
        self.assertIn("223 m²", basis)

    def test_building_never_below_floor(self):
        value, _, _ = estimate_value(dict(asset_type="House", size_sqm=100, age_years=80))
        self.assertAlmostEqual(value, 100 * 15000 * 0.30)

    def test_land_adds_to_house_and_uses_region(self):
        metro, _, _ = estimate_value(dict(asset_type="House", size_sqm=100, age_years=0, land_sqwah=20), "metro")
        rural, _, _ = estimate_value(dict(asset_type="House", size_sqm=100, age_years=0, land_sqwah=20), "provincial")
        self.assertGreater(metro, rural)

    def test_motorbike_declining_balance(self):
        value, _, _ = estimate_value(dict(asset_type="Motorbike", purchase_price_thb=50000, age_years=2))
        self.assertAlmostEqual(value, 50000 * 0.85 ** 2)

    def test_equipment_straight_line_and_condition(self):
        value, _, notes = estimate_value(dict(asset_type="Freezer", purchase_price_thb=16000, age_years=4,
                                              condition="fair"))
        self.assertAlmostEqual(value, 16000 * (1 - 0.9 * 4 / 8) * 0.85)
        self.assertEqual(notes, [])

    def test_gold_and_missing_details(self):
        value, _, _ = estimate_value(dict(asset_type="Gold", weight_baht=2))
        self.assertEqual(value, 90000)
        value, _, notes = estimate_value(dict(asset_type="House"))
        self.assertIsNone(value)
        self.assertTrue(notes)

    def test_defaults_are_noted(self):
        _, _, notes = estimate_value(dict(asset_type="Oven"))
        self.assertTrue(any("typical new price" in n for n in notes))
        self.assertTrue(any("Age not given" in n for n in notes))


class EligibilityTests(unittest.TestCase):
    def run_register(self, claims, docs, **kwargs):
        return assess_assets(claims, docs, **kwargs).set_index("asset_id")

    def test_statuses(self):
        claims = [
            claim("H1", "House", size_sqft=2400, age_years=10),
            claim("O1", "Oven", owned=False, age_years=1),
            claim("M1", "Mixer", age_years=1),
            claim("B1", "Motorbike", purchase_price_thb=50000, age_years=2),
            claim("G1", "Gold", weight_baht=0.02),
        ]
        docs = [doc("H1", lien="none"), doc("O1", "lease_document"), doc("B1", lien="pledged"), doc("G1")]
        reg = self.run_register(claims, docs)
        self.assertEqual(reg.loc["H1", "collateral_status"], "eligible")
        self.assertEqual(reg.loc["O1", "collateral_status"], "not_owned")
        self.assertEqual(reg.loc["M1", "collateral_status"], "needs_ownership_document")
        self.assertEqual(reg.loc["B1", "collateral_status"], "already_pledged")
        self.assertEqual(reg.loc["G1", "collateral_status"], "too_small")
        self.assertAlmostEqual(reg.loc["H1", "lendable_value_thb"], round(reg.loc["H1", "estimated_value_thb"] * 0.6, -2), delta=100)

    def test_cart_bought_with_this_loan_cannot_secure_it(self):
        reg = self.run_register([claim("C1", "Cart", age_years=0)], [doc("C1")],
                                applications=[dict(vendor_id="V1", purpose="New noodle cart")])
        self.assertEqual(reg.loc["C1", "collateral_status"], "financed_by_this_loan")

    def test_car_is_not_confused_with_cart(self):
        reg = self.run_register([claim("K1", "Car", purchase_price_thb=400000, age_years=3)], [doc("K1")],
                                applications=[dict(vendor_id="V1", purpose="New noodle cart")])
        self.assertEqual(reg.loc["K1", "collateral_status"], "eligible_pending_lien_check")

    def test_seeded_catering_stall(self):
        data = load_fixtures(42)
        reg = assess_assets(data.asset_claims, data.asset_evidence, roster=data.roster,
                            applications=data.applications).set_index("asset_id")
        self.assertEqual(reg.loc["A01", "verification_status"], "supported_owned")
        self.assertEqual(reg.loc["A02", "verification_status"], "leased_or_third_party")
        self.assertEqual(reg.loc["A03", "verification_status"], "unverified")
        self.assertTrue(reg.loc["A01", "collateral_status"].startswith("eligible"))
        self.assertGreater(reg.loc["A01", "estimated_value_thb"], 0)
        summary = collateral_summary(reg.reset_index()).set_index("vendor_id").loc["S09"]
        self.assertEqual((summary["assets"], summary["eligible_assets"]), (3, 1))


if __name__ == "__main__":
    unittest.main()
