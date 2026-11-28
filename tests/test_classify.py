"""Rishabh's checks for ingest.py and classify.py. Run: python -m unittest discover -s tests"""
import csv
import unittest
from pathlib import Path

from src.classify import audit_summary, classify_receipts
from src.data import load_fixtures, river_inputs
from src.ingest import IngestError

DATA = Path(__file__).resolve().parent.parent / "data"


def inflow(tx_id, amount=100, claimed="business_sale", ref=None, vendor="S01", day="2026-06-01"):
    return dict(tx_id=tx_id, vendor_id=vendor, date=day, amount=amount, claimed_type=claimed,
                source_channel="promptpay_qr", evidence_ref=ref if ref is not None else f"E-{tx_id}")


def proof(ref, amount=100, kind="merchant_settlement", vendor="S01"):
    return dict(vendor_id=vendor, evidence_ref=ref, amount=amount, evidence_type=kind)


def read_csv(name):
    with open(DATA / name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


class RiverTeaShopTests(unittest.TestCase):
    """S08: the same genuine sales across clean, ordinary-transfer and mixed statements."""

    @classmethod
    def setUpClass(cls):
        cls.fixtures = load_fixtures(42)
        cls.runs = {variant: classify_receipts(*river_inputs(cls.fixtures, variant))
                    for variant in ("clean", "ordinary_transfer", "mixed")}

    def test_accepted_sales_identical_across_variants(self):
        clean = self.runs["clean"][0]
        for variant in ("ordinary_transfer", "mixed"):
            self.assertTrue(self.runs[variant][0].equals(clean), variant)

    def test_only_the_contradicted_claim_is_flagged(self):
        self.assertEqual(int(self.runs["clean"][1]["conflicting_claim"].sum()), 0)
        self.assertEqual(int(self.runs["ordinary_transfer"][1]["conflicting_claim"].sum()), 0)
        mixed_audit = self.runs["mixed"][1]
        flagged = mixed_audit[mixed_audit["conflicting_claim"]]
        self.assertEqual(flagged["amount"].tolist(), [3000])
        self.assertEqual(flagged["classification"].tolist(), ["personal_transfer"])

    def test_transfers_never_reach_sales(self):
        accepted = self.runs["mixed"][0]
        self.assertFalse(accepted["amount"].isin([2000, 3000]).any())
        self.assertTrue((accepted["source_type"] == "business_sale").all())

    def test_matches_diya_sample_csv(self):
        accepted, _ = classify_receipts(read_csv("river_inflows.csv"), read_csv("river_sale_evidence.csv"))
        expected = read_csv("river_accepted_sales.csv")
        self.assertEqual(accepted["tx_id"].tolist(), [row["tx_id"] for row in expected])
        self.assertEqual(accepted["amount"].tolist(), [float(row["amount"]) for row in expected])

    def test_summary_counts(self):
        summary = audit_summary(self.runs["mixed"][1]).set_index("vendor_id").loc["S08"]
        self.assertEqual(summary["personal_transfers"], 2)
        self.assertEqual(summary["conflicting_claims"], 1)
        self.assertEqual(summary["excluded_thb"], 5000)


class FullFixtureTests(unittest.TestCase):
    def test_full_run_with_roster_and_coverage(self):
        data = load_fixtures(42)
        accepted, audit = classify_receipts(data.raw_inflows, data.sale_evidence,
                                            roster=data.roster, coverage=data.coverage)
        self.assertEqual(len(audit), len(data.raw_inflows))
        self.assertEqual(int(audit["conflicting_claim"].sum()), 1)
        self.assertEqual(audit.loc[audit["conflicting_claim"], "vendor_id"].tolist(), ["S08"])
        self.assertFalse(accepted["tx_id"].duplicated().any())
        self.assertEqual(len(accepted), len(audit) - 2)  # only S08's two transfers are excluded


class RuleTests(unittest.TestCase):
    def test_missing_evidence_is_unresolved(self):
        accepted, audit = classify_receipts([inflow("T1")], [])
        self.assertTrue(accepted.empty)
        self.assertEqual(audit["classification"].tolist(), ["unresolved"])

    def test_amount_mismatch_is_unresolved(self):
        accepted, audit = classify_receipts([inflow("T1", amount=100)], [proof("E-T1", amount=150)])
        self.assertTrue(accepted.empty)
        self.assertEqual(audit["classification"].tolist(), ["unresolved"])

    def test_personal_claim_with_settlement_is_unresolved_not_flagged(self):
        _, audit = classify_receipts([inflow("T1", claimed="personal_transfer")], [proof("E-T1")])
        self.assertEqual(audit["classification"].tolist(), ["unresolved"])
        self.assertFalse(audit["conflicting_claim"].any())

    def test_ambiguous_evidence_matches_nothing(self):
        evidence = [proof("E-T1"), proof("E-T1", kind="personal_transfer")]
        _, audit = classify_receipts([inflow("T1")], evidence)
        self.assertEqual(audit["classification"].tolist(), ["unresolved"])

    def test_outside_coverage_is_unresolved(self):
        coverage = [dict(vendor_id="S01", coverage_start="2026-05-01", coverage_end="2026-05-31")]
        _, audit = classify_receipts([inflow("T1", day="2026-06-01")], [proof("E-T1")], coverage=coverage)
        self.assertEqual(audit["classification"].tolist(), ["unresolved"])

    def test_float_amounts_still_match(self):
        accepted, _ = classify_receipts([inflow("T1", amount=0.1 + 0.2)], [proof("E-T1", amount=0.3)])
        self.assertEqual(len(accepted), 1)

    def test_empty_input(self):
        accepted, audit = classify_receipts([], [])
        self.assertTrue(accepted.empty and audit.empty)


class IngestRejectionTests(unittest.TestCase):
    def test_duplicate_tx_id(self):
        with self.assertRaises(IngestError):
            classify_receipts([inflow("T1"), inflow("T1")], [])

    def test_unknown_vendor(self):
        with self.assertRaises(IngestError):
            classify_receipts([inflow("T1", vendor="S99")], [], roster=[dict(vendor_id="S01")])

    def test_non_positive_amount(self):
        with self.assertRaises(IngestError):
            classify_receipts([inflow("T1", amount=0)], [])

    def test_bad_date(self):
        with self.assertRaises(IngestError):
            classify_receipts([inflow("T1", day="01/06/2026")], [])

    def test_missing_column(self):
        row = inflow("T1")
        del row["evidence_ref"]
        with self.assertRaises(IngestError):
            classify_receipts([row], [])


if __name__ == "__main__":
    unittest.main()
