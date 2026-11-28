import unittest
from collections import Counter
from datetime import date

from src.data import load_fixtures, river_inputs


class FixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_fixtures()
        cls.coverage = {row["vendor_id"]: row for row in cls.data.coverage}

    def test_reproducible_and_training_is_separate(self):
        self.assertEqual(self.data, load_fixtures(42))
        labels = {row["vendor_id"] for row in self.data.training_labels}
        self.assertEqual(len(labels), 500)
        self.assertTrue(labels.isdisjoint(self.data.scenario_ids))
        self.assertEqual({row["defaulted"] for row in self.data.training_labels}, {0, 1})

    def test_transaction_keys_coverage_and_evidence(self):
        ids = {row["vendor_id"] for row in self.data.roster}
        self.assertEqual(len(ids), len(self.data.roster))
        for table in (self.data.coverage, self.data.applications, self.data.trade_summaries):
            self.assertEqual(Counter(row["vendor_id"] for row in table), Counter(ids))
        keys = {row["tx_id"] for row in self.data.raw_inflows}
        self.assertEqual(len(keys), len(self.data.raw_inflows))
        evidence = {row["evidence_ref"]: row for row in self.data.sale_evidence}
        self.assertEqual(len(evidence), len(self.data.sale_evidence))
        for row in self.data.raw_inflows:
            vendor = self.coverage[row["vendor_id"]]
            self.assertLessEqual(vendor["coverage_start"], row["date"])
            self.assertLessEqual(row["date"], vendor["coverage_end"])
            self.assertGreater(row["amount"], 0)
            proof = evidence[row["evidence_ref"]]
            self.assertEqual((row["vendor_id"], row["amount"]), (proof["vendor_id"], proof["amount"]))

    def test_review_and_coverage_examples(self):
        mali = next(row for row in self.data.trade_summaries if row["vendor_id"] == "S02")
        totals = Counter()
        for row in self.data.raw_inflows:
            if row["vendor_id"] == "S02":
                totals[row["date"]] += row["amount"]
        early_days = [total for day, total in totals.items() if day < "2026-10-18"]
        late_days = [total for day, total in totals.items() if day >= "2026-10-18"]
        self.assertEqual(len(late_days), 14)
        self.assertGreater(len(early_days), 28)
        self.assertGreater(mali["top_business_buyer_share"], 0.50)
        self.assertGreater(sum(late_days) / 14, 2 * sum(early_days) / len(early_days))
        noi = self.coverage["S03"]
        self.assertEqual((date.fromisoformat(noi["coverage_end"]) - date.fromisoformat(noi["coverage_start"])).days + 1, 14)
        self.assertEqual(self.coverage["S06"]["coverage_start"], "2026-05-01")
        self.assertFalse(any(
            date.fromisoformat(row["date"]).weekday() == 6
            for row in self.data.raw_inflows if row["vendor_id"] == "S06"
        ))

    def test_offer_inputs_and_fixed_price_control(self):
        totals = Counter()
        for row in self.data.raw_inflows:
            if row["vendor_id"] == "S01":
                totals[row["date"][:7]] += row["amount"]
        self.assertEqual(len(totals), 6)
        self.assertGreaterEqual(min(totals.values()), 24000)
        applications = {row["vendor_id"]: row for row in self.data.applications}
        self.assertEqual(applications["S01"]["requested_thb"], 12000)
        self.assertEqual(applications["S01"]["monthly_payment_budget_thb"], 1500)
        self.assertEqual(applications["S04"]["monthly_payment_budget_thb"], 1500)
        self.assertEqual({row["amount"] for row in self.data.raw_inflows if row["vendor_id"] == "S05"}, {50})

    def test_obligations_and_seasonal_refinance(self):
        bills = self.data.business_bills
        self.assertEqual({row["vendor_id"] for row in bills}, {"S06"})
        self.assertEqual(len({row["bill_id"] for row in bills}), 7)
        matched = [row for row in bills if row["account_matches_shop"]]
        self.assertEqual(len(matched), 6)
        self.assertEqual(sum(row["paid_date"] <= row["due_date"] for row in matched), 4)

        applications = {row["vendor_id"]: row for row in self.data.applications}
        liabilities = {row["liability_id"]: row for row in self.data.business_liabilities}
        equipment = liabilities["L-S04-01"]
        self.assertEqual(equipment["vendor_id"], "S04")
        self.assertEqual(equipment["verification_status"], "verified")
        self.assertEqual(applications["S04"]["monthly_payment_budget_thb"] - equipment["monthly_repayment_thb"], 0)
        refinance = applications["S10"]
        declared = liabilities[refinance["refinance_liability_id"]]
        self.assertEqual(declared["vendor_id"], "S10")
        self.assertEqual(declared["verification_status"], "declared")
        self.assertEqual(declared["outstanding_thb"], refinance["requested_thb"])
        self.assertEqual(declared["monthly_repayment_thb"], 2500)
        daily = Counter()
        for row in self.data.raw_inflows:
            if row["vendor_id"] == "S10":
                daily[row["date"]] += row["amount"]
        self.assertLess(daily["2026-09-01"], daily["2026-05-01"])
        self.assertEqual(len(daily), 184)

    def test_river_variants_keep_identical_sales_and_separate_claims(self):
        clean, _ = river_inputs(self.data, "clean")
        ordinary, _ = river_inputs(self.data, "ordinary_transfer")
        mixed, evidence = river_inputs(self.data)
        self.assertEqual(ordinary[:-1], clean)
        self.assertEqual(mixed[:-2], clean)
        self.assertEqual([row["claimed_type"] for row in mixed[-2:]], ["personal_transfer", "business_sale"])
        proof = {row["evidence_ref"]: row["evidence_type"] for row in evidence}
        self.assertEqual([proof[row["evidence_ref"]] for row in mixed[-2:]], ["personal_transfer"] * 2)

    def test_collateral_evidence_follows_claim_keys(self):
        claims = {row["asset_id"]: row for row in self.data.asset_claims}
        evidence = {row["asset_id"]: row for row in self.data.asset_evidence}
        self.assertEqual(set(claims), {"A01", "A02", "A03"})
        self.assertEqual(evidence["A01"]["evidence_type"], "ownership_document")
        self.assertEqual(evidence["A02"]["evidence_type"], "lease_document")
        self.assertNotIn("A03", evidence)
        for asset_id, proof in evidence.items():
            claim = claims[asset_id]
            self.assertEqual((proof["vendor_id"], proof["evidence_ref"]), (claim["vendor_id"], claim["evidence_ref"]))
            self.assertEqual(proof["encumbrance_status"], "unknown")
