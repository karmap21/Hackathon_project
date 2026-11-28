# Yash's scoring modules: handover

**Branch:** `yash/scoring` · **Files:** `src/features.py`, `src/model.py`, `src/asset_valuation.py`, `tests/test_yash_scoring.py` · **Check:** `python -m unittest discover -s tests` (51 tests, all pass; 8 skipped are Diya's pipeline tests that wait for `src/pipeline.py`).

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
| Bills | 30% | share of shop bills paid by the due date (needs ≥ 3 bills) | 0% | 100% |
| History | 20% | covered days of records | 90 days | 365 days |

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
5. **Enough history to score:** at least 90 covered days, positive income and at least 2 cycles. Otherwise the shop gets "insufficient history" with a null score.

**Income streams:** accepted rows may be `business_sale` or `harvest_payment`. `salary` is rejected on purpose, because MASTER.md excludes salaries. Turning it on is a one-line change in `ELIGIBLE_SOURCE_TYPES`, but it needs team agreement.

## Interfaces (for Karma's pipeline)

```python
from src.features import build_features
from src.model import train_model, score_vendors

daily, features = build_features(roster, accepted_sales, coverage, as_of="2026-10-31")  # months=6 default
card, metrics  = train_model(features, training_labels, seed=42, obligations=obligations)
scores         = score_vendors(card, features, obligations)
```

- **Inputs** are lists of dicts or DataFrames.
  - `accepted_sales` comes from Rishabh's `classify_receipts`.
  - `obligations` is Rishabh's `assess_obligations(...)` output. Only `bills_counted, bills_on_time, bills_on_time_share, bills_period` are read. Pass `None` until it is wired in, and bills are treated as not supplied.
- **`daily`:** `vendor_id, date (ISO), gross_receipts_thb, covered`, one row per shop per window day. Uncovered days are NaN.
- **`features`:** one row per rostered shop.
  - Scored measures: `cycle, typical_gap_days, cycles_observed, periods_with_income, period_coverage, period_variation, covered_days, history_sufficient`.
  - Contract columns `avg_daily_income, volatility_ratio, income_trend, active_days_pct, round_payment_share, monthly_receipts_thb` are still produced for policy, review and the UI.
- **`scores`:** `vendor_id, pd_demo, score, reasons`, plus `regularity_points, bills_points, history_points, total_points, weights_used, scorecard_version` for Adi's breakdown.
  - Unscorable shops have null score and PD and `reasons == []`.
  - Scored shops always get 3 reasons: regularity, bills (or "no bills supplied"), history. Each quotes the measured quantity and dates.
- **`train_model`** keeps the planned name and signature but **fits nothing**. With only synthetic labels, a fitted model would just learn back Diya's generator rules. It returns the fixed scorecard and an AUC against the synthetic labels as a sanity check: **0.645** on seed 42 (500 training shops, 227 defaults, named S-cases excluded). The AUC is modest by design, because Diya's labels also depend on sales size and trend, which we choose not to score.

## Asset valuation (for Rishabh's collateral register)

`estimate_asset_values(register, as_of)` adds `estimated_value_thb` and `value_basis`:

```
value = demo new price × max(20%, 1 − age ÷ useful life)
```

- If the age is unknown it assumes 3 years and says so.
- Only `supported_owned` assets get a value. Leased and unverified assets get null.
- The demo price table (freezer ฿15,000 over 7 years, oven, mixer, cart, motorbike and others) is made up and labelled *"Illustrative estimate… not an appraisal."*
- It never touches the score or terms.

## Current results on Diya's fixtures (seed 42)

Without Rishabh's `seasonality.py` merged, and with a stub for S06's bills (4 of 6 on time):

| Shop | Score | Band | Why |
|---|---:|---|---|
| S01 Somchai | 747 | B | Perfectly regular, no bills in fixtures yet, 184 days of history |
| S02 Mali | 676 | B | Regular weeks, 36% variation from the final surge (review still catches it) |
| S03 Noi | — | — | 14 days: insufficient history |
| S04 Lek | 723 | B | Affordability, not score, blocks the offer |
| S05 Pim | 747 | B | Fixed ฿50 prices are not penalised |
| S06 Dao | 701 | B | Sunday closures fine; 4 of 6 bills on time lowers the score |
| S08 River | 747 | B | Clean and mixed versions score identically (tested) |
| S09 Catering | 720 | B | Collateral does not change the score |
| S10 Kanya | 732 | B | 745 once `seasonality.py` is merged |

## Needs a team decision

1. **Somchai (S01) is 747 (B), not A.** MASTER.md's ฿1,066.19 payment assumes an A rate. S01 is meant to have 6 electricity and 6 stall-rent bills all paid on time, but Diya's generator only creates bills for S06 so far. With those 12 bills, S01 scores **778 (A)**. **Ask Diya to add S01's bills.**
2. **Bills now count in the score (30%).** MASTER.md previously said bills were lender evidence only and that S06's "score is unchanged by bills". That check no longer holds. Karma and Rishabh should confirm.
3. **The points scorecard replaces logistic regression.** It is the same interface, so nothing else needs to change. Karma should confirm, and the deck wording should say "fixed, explained weights, to be calibrated with a lender pilot".
4. **Seasonal profiles vs fixtures:** Diya's tea (S08) and flower (S02) shops have flat sales, but Rishabh's profiles expect seasonal dips for those stall types. Dividing by the index then makes them look *less* regular (S08 747 → 734). Either Diya shapes those sales to the profile, or Rishabh uses a flat profile for them.
5. **Partial credit for late bills** (1–29 days late counting half) was discussed. It isn't built, so that "on time" means exactly what Rishabh's lender view shows. Easy to add if wanted.
6. **The history anchor is 365 days**, so 6-month shops get 34 history points and the demo's highest possible score is 778 (747 without bills). That's honest, but it narrows the spread. It's a demo setting in `Scorecard.history_anchor`.

## Not done

- Wiring into `src/pipeline.py` (Karma).
- A seasonal-earner fixture, for example a farmer with 12+ months (Diya, optional).
- Real calibration of the weights, which needs repayment outcomes from a lender pilot.
