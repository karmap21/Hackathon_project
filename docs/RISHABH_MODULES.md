# Rishabh's modules: handoff notes

Branch: `rishabh/intake-review-policy`. Built with Claude Code. Libraries: **pandas only** (already in the team's list, no new dependencies). Python 3.11+.

Run the tests from the repository root:

```
python -m unittest discover -s tests
```

## Status

| Module | Status | Used by |
|---|---|---|
| `src/ingest.py` | Done, tested | Called inside `classify.py`. Anyone can reuse `prepare_inflows` |
| `src/classify.py` | Done, tested | **Yash** (accepted sales), `review.py` (audit), **Karma** (pipeline), **Adi** (lender summary) |
| `src/review.py` | Next | `policy.py`, Karma |
| `src/policy.py` | To do | Karma, Adi |
| `src/obligations.py` | To do | `policy.py`, Karma, Adi |
| `src/seasonality.py` | To do | `policy.py`, `review.py` |
| `src/collateral.py` | To do | Karma, Adi |

## How to use the classifier

```python
from src.data import load_fixtures
from src.classify import classify_receipts, audit_summary

data = load_fixtures(42)
accepted_sales, audit = classify_receipts(
    data.raw_inflows, data.sale_evidence,
    roster=data.roster, coverage=data.coverage,   # optional extra checks
)
lender_counts = audit_summary(audit)
```

Both inputs can be Diya's lists of records or pandas DataFrames. Everything returned is a pandas DataFrame.

### `accepted_sales` → Yash

One row per accepted business sale, sorted by `vendor_id, date, tx_id`.

| Column | Type | Notes |
|---|---|---|
| `tx_id` | str | Unique |
| `vendor_id` | str | |
| `date` | str | `YYYY-MM-DD` |
| `amount` | float | THB, always positive |
| `source_type` | str | Always `business_sale` |

Use this for **both training and scoring**. Never read `raw_inflows` directly for features, or personal transfers will leak into the score.

### `audit` → review.py, Karma

One row per inflow: `tx_id, vendor_id, date, amount, claimed_type, evidence_type, classification, reason, conflicting_claim`.

### `audit_summary(audit)` → Adi (lender screen)

One row per shop: `vendor_id, business_sales, personal_transfers, unresolved, conflicting_claims, excluded_thb`. Counts only, no transaction detail, so it is safe to show.

## Classification rules

An inflow is matched to its source record on `vendor_id`, `evidence_ref` and `amount` (compared in satang so floats never mismatch). The shop's own label is never enough on its own.

| Shop claims | Source record says | Result | Flagged for review? |
|---|---|---|---|
| business sale | merchant settlement | `business_sale` (counts) | no |
| personal transfer | personal transfer | `personal_transfer` (excluded) | no |
| business sale | personal transfer | `personal_transfer` (excluded) | **yes**, conflicting claim |
| personal transfer | merchant settlement | `unresolved` (excluded) | no |
| anything | no single matching record | `unresolved` (excluded) | no |
| anything | dated outside statement coverage | `unresolved` (excluded) | no |

## What makes it fail loudly

`ingest.IngestError` is raised, instead of returning a quietly wrong result, for: duplicate `tx_id`, blank IDs, a vendor missing from the roster, zero, negative or non-numeric amounts, dates not in `YYYY-MM-DD`, unknown `claimed_type`, missing columns, or two coverage intervals for one shop.

## Checks that pass

- River tea shop (S08): clean, ordinary-transfer and mixed versions give **identical accepted sales**. Only the ฿3,000 false sale claim is flagged.
- Matches Diya's `data/river_accepted_sales.csv`.
- Full seeded run: the only excluded inflows are S08's two transfers, and exactly one conflicting claim exists.
- Every rejection case above has a test. 25 tests pass including Diya's.

## What I need from others

- **Yash:** agree one shared function for the daily history (covered zero-sales days = 0, uncovered days = unknown). `review.py` and `seasonality.py` need the same daily totals as your features.
- **Karma:** call order in `pipeline.py` is `classify_receipts` → Yash's `build_features` → `review_payments` → `assess_offers`. The lender table and portfolio should use the demo scenario IDs only, not the 500 training shops.
