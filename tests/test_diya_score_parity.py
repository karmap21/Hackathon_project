"""Paired River statements must yield identical inputs to the fitted model."""

import importlib.util
import unittest

from src.data import load_fixtures, river_inputs
from src.scenarios import AS_OF


@unittest.skipUnless(
    all(importlib.util.find_spec(f"src.{module}") for module in ("classify", "features", "model")),
    "The classifier and shared scoring modules are needed",
)
class RiverScoreParityTests(unittest.TestCase):
    def test_personal_inflows_do_not_change_the_fitted_score(self):
        import pandas as pd
        from pandas.testing import assert_frame_equal

        from src.classify import classify_receipts
        from src.features import build_features
        from src.model import score_vendors, train_model

        fixtures = load_fixtures()
        training_ids = {row["vendor_id"] for row in fixtures.training_labels}
        training_roster = [row for row in fixtures.roster if row["vendor_id"] in training_ids]
        training_coverage = [row for row in fixtures.coverage if row["vendor_id"] in training_ids]
        accepted, _ = classify_receipts(
            [row for row in fixtures.raw_inflows if row["vendor_id"] in training_ids],
            [row for row in fixtures.sale_evidence if row["vendor_id"] in training_ids],
            training_roster, training_coverage,
        )
        _, features = build_features(pd.DataFrame(training_roster), accepted, pd.DataFrame(training_coverage), AS_OF)
        model, _ = train_model(features, pd.DataFrame(fixtures.training_labels), seed=42)

        roster = pd.DataFrame([row for row in fixtures.roster if row["vendor_id"] == "S08"])
        coverage = pd.DataFrame([row for row in fixtures.coverage if row["vendor_id"] == "S08"])
        feature_rows, scores = {}, {}
        for variant in ("clean", "ordinary_transfer", "mixed"):
            inflows, evidence = river_inputs(fixtures, variant)
            sales, _ = classify_receipts(inflows, evidence, roster, coverage)
            _, feature_rows[variant] = build_features(roster, sales, coverage, AS_OF)
            scores[variant] = score_vendors(model, feature_rows[variant])

        self.assertEqual(len(scores["clean"]), 1)
        self.assertTrue(pd.notna(scores["clean"].iloc[0]["score"]))
        self.assertTrue(pd.notna(scores["clean"].iloc[0]["pd_demo"]))
        self.assertGreater(len(scores["clean"].iloc[0]["reasons"]), 0)
        for variant in ("ordinary_transfer", "mixed"):
            with self.subTest(variant=variant):
                assert_frame_equal(feature_rows["clean"], feature_rows[variant])
                assert_frame_equal(scores["clean"], scores[variant])
