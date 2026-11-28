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
| `src/review.py` | Done, tested | `policy.py`, **Karma** (pipeline), **Adi** (review reasons on both screens) |
| `src/seasonality.py` | Profiles done. Low-season receipts come with `policy.py` | `review.py`, `policy.py` |
| `src/policy.py` | Next | Karma, Adi |
| `src/obligations.py` | To do | `policy.py`, Karma, Adi |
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

## How to use the review step

```python
from src.review import review_payments, covered_daily

reviews = review_payments(accepted_sales, audit, data.trade_summaries,
                          data.coverage, data.roster, as_of="2026-10-31")
```

One row per rostered shop:

| Column | Type | Notes |
|---|---|---|
| `review_required` | bool | True means no automatic offer |
| `review_reasons` | list[str] | Plain-English, with amounts and dates. Empty when not referred. Show these to the lender |
| `top_business_buyer_share` | float or null | From the trade summary |
| `final14_to_baseline_ratio` | float or NaN | Seasonally adjusted. NaN when it can't be measured, never 0 |
| `final14_mean_thb`, `baseline_mean_thb`, `baseline_days` | float, float, int | The numbers behind the ratio |
| `conflicting_claims` | int | From the classifier |
| `measurement_notes` | list[str] | What couldn't be measured and why. Not reasons for referral |

**Rules** (demo thresholds, at the top of `review.py`):

1. Any claimed sale that the source record shows is a personal transfer refers the shop.
2. Largest business buyer share **above 50%** *and* final-14-day mean **above 2×** the earlier mean refers the shop. The earlier period needs at least 28 covered days and positive sales.
3. Daily receipts are divided by the stall type's seasonal index first (`src/seasonality.py`), so an expected rainy-season dip or festival peak alone never refers a shop.
4. A missing measurement is reported in `measurement_notes` and never triggers a referral by itself.

**Seeded result:** only S02 (65% buyer share, 3.2× surge) and S08 (one ฿3,000 false sale claim) are referred. S05's fixed prices and S10's rainy-season dip are not. S03's trend is unavailable (14 days of history).

`covered_daily(accepted_sales, coverage, as_of)` returns `vendor_id, date, gross_receipts_thb, covered`: covered closures are 0 and uncovered days are absent. **Yash**, use this or tell me if your version differs, so review and features agree.

## Seasonal profiles

`src/seasonality.py` holds one 12-month index per stall type, averaging 1.0. These are **demo assumptions**, label them that way on screen. Juice, tea and som tam dip in the rainy season (June to October). Flowers peak in February, April and August. Every other stall type is flat. `monthly_index(stall_type, month)` and `low_season_index(stall_type)` are the lookups.

## What makes it fail loudly

`ingest.IngestError` is raised, instead of returning a quietly wrong result, for: duplicate `tx_id`, blank IDs, a vendor missing from the roster, zero, negative or non-numeric amounts, dates not in `YYYY-MM-DD`, unknown `claimed_type`, missing columns, or two coverage intervals for one shop.

## Checks that pass

- River tea shop (S08): clean, ordinary-transfer and mixed versions give **identical accepted sales**. Only the ฿3,000 false sale claim is flagged.
- Matches Diya's `data/river_accepted_sales.csv`.
- Full seeded run: the only excluded inflows are S08's two transfers, and exactly one conflicting claim exists.
- Every rejection case above has a test.
- Review: only S02 and S08 are referred; River tea shop is referred only in the mixed version; the 50% and 2× thresholds are tested on both sides; a missing buyer share never refers.
- 46 tests pass on this branch, including Diya's (4 integration tests skip until `pipeline.py` lands).

## What I need from others

- **Yash:** agree one shared function for the daily history (covered zero-sales days = 0, uncovered days = unknown). `review.py` and `seasonality.py` need the same daily totals as your features.
- **Karma:** call order in `pipeline.py` is `classify_receipts` → Yash's `build_features` → `review_payments` → `assess_offers`. The lender table and portfolio should use the demo scenario IDs only, not the 500 training shops.
