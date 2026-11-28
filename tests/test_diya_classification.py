"""Independent regression for the paired River Tea Shop statements."""

import importlib.util
import unittest

from src.data import load_fixtures, river_inputs


@unittest.skipUnless(
    importlib.util.find_spec("src.classify"), "The shared classifier has not landed"
)
class RiverClassificationTests(unittest.TestCase):
    def test_same_accepted_sales_and_only_the_contradiction_is_flagged(self):
        from pandas.testing import assert_frame_equal
        from src.classify import classify_receipts

        fixtures = load_fixtures()
        accepted_by_variant = {}
        for variant, expected_conflicts in (
            ("clean", 0), ("ordinary_transfer", 0), ("mixed", 1),
        ):
            with self.subTest(variant=variant):
                inflows, evidence = river_inputs(fixtures, variant)
                accepted, audit = classify_receipts(
                    inflows, evidence, fixtures.roster, fixtures.coverage
                )
                self.assertEqual(int(audit["conflicting_claim"].sum()), expected_conflicts)
                accepted_by_variant[variant] = accepted.sort_values("tx_id").reset_index(drop=True)

        for variant in ("ordinary_transfer", "mixed"):
            assert_frame_equal(accepted_by_variant["clean"], accepted_by_variant[variant])

    def test_duplicate_transaction_id_is_rejected(self):
        from src.classify import classify_receipts
        from src.ingest import IngestError

        inflows, evidence = river_inputs(load_fixtures(), "clean")
        with self.assertRaises(IngestError):
            classify_receipts(inflows + [inflows[0]], evidence)
