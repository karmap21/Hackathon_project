# Yash's scoring modules: handover

**Branch:** `yash/scoring` · **Files:** `src/features.py`, `src/model.py`, `tests/test_yash_scoring.py` · **Check:** `python -m unittest discover -s tests` (51 tests, all pass; 8 skipped are Diya's pipeline tests that wait for `src/pipeline.py`).

## What the score is

A **VendorCredit cash-flow score from 300 to 850**. It is separate from the National Credit Bureau's AA–HH score and labelled that way. It measures **how reliable a shop's income and bills are**, not how big the shop is. How much a shop can borrow is decided separately by Rishabh's affordability check in `policy.py`.

The vendor requests their own profile and chooses which lender sees it. The lender pays per assessment. See "Business model and licensing" in MASTER.md.

## How a score is calculated

**Step 1: turn each measurement into 0–100 points with a ruler.** Choose a worst value (0 points) and a best value (100 points). The shop's points are how far along that ruler it sits:

```
points = 100 × (value − worst) ÷ (best − worst), capped to 0..100
```

**Step 2: three factors, fixed weights.**

| Factor | Weight | Measurement | Worst → 0 pts | Best → 100 pts |
|---|---:|---|---|---|
| Regularity | 50% | Average of two parts: | | |
| | | share of the shop's own cycles with income | 0% | 100% |
| | | how much cycle totals vary (std dev ÷ mean) | 100% | 0% |
| Bills | 30% | punctuality of the shop's verified bills (needs ≥ 3 bills), see below | 0% | 100% |
| History | 20% | covered days of records | 90 days | 365 days |

**Bill punctuality.** Bill payment dates come from **Adi's app**: `views/verify.bill_rows()` reads the due and paid dates off each uploaded bill proof and says whether the proof passed its checks. A bill counts only if `verified` is true and the account is in the shop's name (`account_matches_shop`). Adi's own `on_time` and `days_late` columns are ignored, because lateness is recomputed from the two dates so every bill follows the same rule. `summarise_bills()` judges timing for counted bills due inside the window:

| Bill | Credit |
|---|---:|
| Paid on or before the due date | 1 |
| Paid 1–29 days late, or unpaid and under 30 days overdue | 0.5 |
| Paid 30+ days late, or unpaid and 30+ days overdue | 0 |
| Unpaid and not yet due | skipped |

Bills due in the last 3 months count double. The weighted average credit (0 to 1) goes on the ruler above.

**Step 3: weighted average → total (0–100).** If a factor can't be measured, for example a shop with no bills, it is left out and the other weights are scaled up to add to 1. It is never counted as zero.

**Step 4: score and demo PD.**

```
score   = round(300 + 5.5 × total)
pd_demo = 1 − total ÷ 100            (so score = round(850 − 550 × pd_demo), as MASTER.md planned)
```

Bands are applied in Rishabh's `policy.py`: A 750+, B 650–749, C 550–649, D below 550.

**Worked example:** regularity 92.5, bills 100, history 34.
Total = 0.5 × 92.5 + 0.3 × 100 + 0.2 × 34 = 83.05, so the score is 300 + 5.5 × 83.05 = **757 (A)**. This is checked in the tests.

### What is deliberately *not* scored

- **Income level:** informal shops are small. Size belongs in affordability, not reliability.
- **Income trend:** a fair trend needs a same-season-last-year comparison, and the demo only has 6 months.
- **Criminal records, salaries, owner identity, household spending:** excluded by MASTER.md and Thailand's data protection law (PDPA).

## Seasonality and irregular earners

Regularity is judged **against the shop's own rhythm, not the calendar**:

1. **Find the cycle** from the typical gap between income days: up to 7 days is *weekly*, up to 35 is *monthly*, anything longer is *per payment* (for example a farmer paid each harvest).
2. **Weekly or monthly:** split covered time into whole weeks (Mon–Sun) or whole months, then count:
   - how many periods had any income;
   - how much the period totals vary.
   - Dao's bakery, closed every Sunday, still has income every week, so it isn't marked irregular.
3. **Seasonal adjustment:** before measuring variation, each period's total is divided by the stall type's seasonal index from Rishabh's `seasonality.py`. Kanya's expected rainy-season dip (S10) then reads as regular: variation drops from 7% to under 1%. If `seasonality.py` isn't merged yet, the index is flat (1.0) and nothing breaks.
4. **Per-payment earners:**
   - expected payments = covered days ÷ typical gap;
   - coverage = payments received ÷ payments expected;
   - variation = how much payment amounts differ.
   - A farmer paid ฿100k and ฿90k six months apart scores about 96 regularity points (tested).
5. **Several income streams:** a shop with daily sales *and* a monthly verified wage has each stream measured on its own cycle (sales by week, wages by month). The two results are then combined, weighted by each stream's share of income. Without this, the salary week makes weekly totals spike and a steady earner looks irregular. The integrated demo scores Mali at 729 with verified wages and 673 without them. A shop with one stream is unaffected. The seasonal index applies to sales only, and the per-stream detail is in the `income_streams` feature column.
6. **Enough history to score:** at least 90 covered days, positive income and at least 2 cycles. Otherwise the shop gets "insufficient history" with a null score.

**Income streams:** accepted rows may be `business_sale`, `harvest_payment` or `wage_income`. `wage_income` only ever comes from Rishabh's `mixed_accounts.py`, which emits it solely for a **verified** employer. Any other label, such as `salary`, is rejected.

## Interfaces (for Karma's pipeline)

```python
from src.features import build_features
from src.model import train_model, score_vendors

daily, features = build_features(roster, accepted_sales, coverage, as_of="2026-10-31")  # months=6 default
bills          = verify.bill_rows(proofs, vendor_id)             # Adi's views/verify.py, one call per shop
card, metrics  = train_model(features, training_labels, seed=42, bills=bills)
scores         = score_vendors(card, features, bills)
```

- **Inputs** are lists of dicts or DataFrames.
  - **Business transactions come from Rishabh.** `accepted_sales` is his `classify_receipts` output, or the income ledger from `classify_mixed_account`.
  - **Bills come from Adi.** `bills` is his `views/verify.bill_rows()` output: `vendor_id, bill_id, bill_type, period, due_date, paid_date, verified, account_matches_shop, ...`. Pass `None`, and bills are treated as not supplied.
  - **Wiring note for Karma:** Adi's app passes the persona (for example `somchai`) as `vendor_id`, so map it to the roster ID (`S01`) before scoring, or the bills won't join to the shop. His sample proofs cover 12 months, but only bills due inside the 6-month window count.
- **`daily`:** `vendor_id, date (ISO), gross_receipts_thb, covered`, one row per shop per window day. Uncovered days are NaN.
- **`features`:** one row per rostered shop.
  - Scored measures: `cycle, typical_gap_days, cycles_observed, periods_with_income, period_coverage, period_variation, covered_days, history_sufficient`.
  - Contract columns `avg_daily_income, volatility_ratio, income_trend, active_days_pct, round_payment_share, monthly_receipts_thb` are still produced for policy, review and the UI.
- **`scores`:** `vendor_id, pd_demo, score, reasons`, plus `regularity_points, bills_points, history_points, total_points, weights_used, scorecard_version` for Adi's breakdown.
  - Unscorable shops have null score and PD and `reasons == []`.
  - Scored shops always get 3 reasons: regularity, bills (or "no bills supplied"), history. Each quotes the measured quantity and dates.
- **`train_model`** keeps the planned name and signature but **fits nothing**. With only synthetic labels, a fitted model would just learn back Diya's generator rules. It returns the fixed scorecard and an AUC against the synthetic labels as a sanity check: **0.645** on seed 42 (500 training shops, 227 defaults, named S-cases excluded). The AUC is modest by design, because Diya's labels also depend on sales size and trend, which we choose not to score.

## Asset valuation

Rishabh's `collateral.py` estimates asset values with a depreciation model and loan-to-value. The separate `asset_valuation.py` I first wrote was removed to avoid two versions.

## Current results: full pipeline, all branches combined (seed 42)

These come from a local combined branch with Rishabh's `intake-review-policy` and Diya's `fixtures-tests`. Diya's data goes through Rishabh's classifier, bill checks, review and seasonality, then this score, then Rishabh's loan policy. All 117 tests pass. The only 4 skipped wait for `src/pipeline.py`.

| Shop | Score | Band | Outcome | Why |
|---|---:|---|---|---|
| S01 Somchai | 747 | B | Offer ฿12,000 at 15%, ฿1,083.10/month | Perfectly regular, but no bills in the fixtures yet |
| S02 Mali | 667 | B | Manual review | Wholesale-buyer surge caught by review |
| S03 Noi | — | — | Insufficient history | 14 days of records |
| S04 Lek | 723 | B | No offer | Existing loan uses the whole budget |
| S05 Pim | 747 | B | Offer ฿10,000 | Fixed ฿50 prices are not penalised |
| S06 Dao | 729 | B | Offer ฿10,000 | Sunday closures fine; 4 of 6 bills on time, 2 under 30 days late (83 bill points) |
| S08 River | 734 | B | Manual review | False sale claim caught; clean and mixed versions score identically |
| S09 Catering | 720 | B | Offer ฿10,000 | Collateral does not change the score |
| S10 Kanya | 745 | B | Offer ฿10,000 | Rainy-season dip adjusted away (under 1% variation) |
| S11 mixed account | 747 | B | (scored on its own) | Diya's personal-account shop; with the employer test data, verified wages flow through |

## Needs a team decision

1. **Somchai (S01) is 747 (B), not A**, so the live offer is ฿1,083.10/month at 15%, not the deck's ฿1,066.19 at 12%. MASTER.md's ฿1,066.19 payment assumes an A rate. S01 is meant to have 6 electricity and 6 stall-rent bills all paid on time, but Diya's generator only creates bills for S06 so far. With those 12 bills, S01 scores **778 (A)**. **Ask Diya to add S01's bills.**
2. **Bills count in the score (30%).** Rishabh has already handed timeliness to scoring, so this matches his branch. MASTER.md's old S06 check "score unchanged by bills" no longer holds. Karma should confirm.
3. **The points scorecard replaces logistic regression.** It is the same interface, so nothing else needs to change. Karma should confirm, and the deck wording should say "fixed, explained weights, to be calibrated with a lender pilot".
4. **Seasonal profiles vs fixtures:** Diya's tea (S08) and flower (S02) shops have flat sales, but Rishabh's profiles expect seasonal dips for those stall types. Dividing by the index then makes them look *less* regular (S08 747 → 734). Either Diya shapes those sales to the profile, or Rishabh uses a flat profile for them.
5. **Late-bill rule:** half credit for 1–29 days late, none for 30+, recent bills double. These are demo settings in `features.py`.
6. **The history anchor is 365 days**, so 6-month shops get 34 history points and the demo's highest possible score is 778 (747 without bills). That's honest, but it narrows the spread. It's a demo setting in `Scorecard.history_anchor`.

## Not done

- Wiring into `src/pipeline.py` (Karma).
- A seasonal-earner fixture, for example a farmer with 12+ months (Diya, optional).
- Real calibration of the weights, which needs repayment outcomes from a lender pilot.
