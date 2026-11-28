# Rishabh's modules: handoff notes

Branch: `rishabh/intake-review-policy`. Built with Claude Code. Libraries: pandas and NumPy only. Python 3.11+.

```
python -m unittest discover -s tests
```

**My job:** tell business money from personal money, check payments for gaming, verify bills, estimate collateral, and turn the score into a loan offer. **Yash** scores the business and judges how regularly bills are paid.

## Status

| Module | What it does | Used by |
|---|---|---|
| `src/ingest.py` | Rejects broken input (duplicate IDs, unknown shops, bad amounts or dates) | Everything below |
| `src/classify.py` | Payments **with** a merchant record: business sale or personal transfer | **Yash**, Karma |
| `src/statement_reader.py` | Bank statement PDF → transactions, with balance tamper checks | `mixed_accounts.py`, **Adi** (upload screen) |
| `src/mixed_accounts.py` | Payments on a **mixed personal account**: customers, wages, family, own money, suppliers, staff, plus gaming flags | **Yash**, `review.py`, Karma |
| `src/review.py` | Refers a shop to a human reviewer | `policy.py`, Karma, Adi |
| `src/seasonality.py` | Seasonal pattern per stall type, quiet-month receipts | `review.py`, `policy.py` |
| `src/obligations.py` | Bill payee checks, existing business loans | **Yash** (verified bills), `policy.py`, Adi |
| `src/collateral.py` | Asset estimate, lendable value, collateral status | Karma, Adi |
| `src/policy.py` | Status, band, amount, monthly payment, expected loss, portfolio | Karma, Adi |

## 1. Business vs personal money

### Accounts with merchant records: `classify.py`

```python
accepted_sales, audit = classify_receipts(d.raw_inflows, d.sale_evidence, roster=d.roster, coverage=d.coverage)
```

| Shop claims | Source record says | Result | Flagged? |
|---|---|---|---|
| business sale | merchant settlement | `business_sale` (counts) | no |
| personal transfer | personal transfer | excluded | no |
| business sale | personal transfer | excluded | **yes** |
| anything | no match, or outside statement dates | `unresolved`, excluded | no |

### Mixed personal accounts: `mixed_accounts.py`

Most informal workers have one personal PromptPay account. Customers, employers paying from *their* personal accounts, family, friends and suppliers all use it. One transfer rarely says what it is, but the **relationship with each counterparty** does, so this classifies counterparties first.

```python
income, expenses, audit, counterparties, flags = classify_mixed_account(
    transactions, declared_counterparties, as_of="2026-10-31")
```

| Counterparty | How it's recognised | Counts as income? |
|---|---|---|
| Customer | 4 or fewer payments, each ฿1,000 or less, money not sent back | Yes, `business_sale` |
| Employer, verified | Declared by the vendor, **verified** (employer letter, social security record), regular paydays (gap spread ≤ 3 days), steady amounts (variation ≤ 25%) | Yes, `wage_income` |
| Employer, declared only | As above but not verified yet | **No** until verified. Shown as "waiting for employer confirmation" |
| Family or friend | Declared, or a repeat or large payer that isn't a customer or a verified employer | No |
| Own account, lender | Reported by the bank or declared | No (a loan is debt, not income) |
| Supplier, staff (money out) | Declared, or a merchant with a stock memo ("ค่าของ", "วัตถุดิบ") | Business expense |
| Anyone else (money out) | | Personal spending |

**Gaming checks** (sent to `review.py`, never change the score by themselves):

- `round_trip`: at least half the money received from someone is sent back to them. Catches a friend sending ฿3,000 every week and getting it back the next day.
- `new_regular_payer`: a payer first seen in the last 60 days who provides at least 30% of all money in.
- `declared_role_mismatch`: declared as an employer, but the payments look nothing like pay.

Flags only apply to money that would otherwise count. Money from family is excluded anyway, so it can't inflate income.

**"Who pays you?" questions.** `payers_to_confirm(counterparties)` lists the regular payers that look like pay but don't count yet, one card each for Adi's screen: `vendor_id, counterparty_ref, label` (for example "Salary"), `payments, monthly_amount_thb, first_seen, last_seen, declared, reason`. `declared` is true when the vendor already said "employer" and only proof is missing. Payers caught sending money back, or employers that don't pay like one, are never offered: they go to review. The vendor's answer comes back as a declaration (`declared_role` "employer" or "family", `verification_status` "verified" or "declared", `evidence_ref`). Re-run `classify_mixed_account` with it; only verified employers become `wage_income`. On Diya's packs, Mali gets one card ("Salary", 9 payments, about ฿6,350 a month), and answering yes with proof moves ฿57,600 into wages. Niran's ฿50,300 of contract shifts works the same way.

`income` has the same columns as `accepted_sales` (`tx_id, vendor_id, date, amount, source_type`), so **Yash** can stack the two. `source_type` is `business_sale` or `wage_income`.

Counterparties are pseudonymous refs. No names are stored.

### Bank statement PDFs: `statement_reader.py`

Turns an uploaded statement PDF into rows for `classify_mixed_account`. It reads the PDF's text, with no OCR or AI, and nothing leaves the laptop.

```python
from src.statement_reader import read_statement
result = read_statement(pdf_bytes, vendor_id="S11")       # ValueError if not a readable PDF
income, expenses, audit, counterparties, flags = classify_mixed_account(
    result.transactions, declared_counterparties)
if not result.trustworthy:                                 # show result.issues, send to review
    ...
```

- **Layouts, picked automatically:**
  1. The pipe layout of `data/samples/SAMPLE_statement_S11.pdf` (`date time | type | From/To: masked name account | ±amount | Bal balance | Note`). Thai Buddhist-era years and Thai type words are understood.
  2. **Diya's live-demo statements** (`data/live-demo/demo0N/personal-account-statement.pdf`): monthly sections with opening and closing balances, one amount per line. Money in or out comes from the running balance. Payers aren't named, so each anonymous "PromptPay transfer" is its own payer, and named descriptions ("Family gift", "Salary", "Stock and supplies") are grouped. All three packs read back **identical** to Diya's CSVs (138, 183 and 43 rows), with every balance checking out.

  Each bank prints statements differently, so a pilot adds one layout per bank, or uses the Bank of Thailand's consent-based data sharing instead.
- **Live-demo results** (no employer declared): Mali has ฿45,030 of sales, with her ฿57,600 salary held back until her employer is declared and verified. Niran has ฿65,030 of sales, with ฿50,300 of contract-shift pay held back. Pim has ฿13,420 of sales; her ฿2,000 loan and family gifts are excluded. To count wages in the demo, pass a declared counterparty marked `verified` for the salary payer.
- **Type → counterparty kind:** PromptPay/transfer → personal, QR payment/business transfer → merchant, bill payment → biller, own account → own_account, loan → lender. Cash deposits are kept neutral because their source is unknown.
- **Tamper checks:** every row's balance must follow from the previous balance and the amount, and the last balance must match the closing balance. Rows outside the statement period are reported. Lines that can't be read are counted and left out, never guessed. Any of these makes `trustworthy` false.
- **Privacy:** masked names and accounts are hashed per shop into `counterparty_ref` and dropped. The account holder's name isn't returned.
- **Sample:** `python -m tools.sample_statement` rebuilds the fictional sample from Diya's S11 fixture. Every page says SAMPLE and the issuer is a made-up "Sample Bank". Reading it back gives the same result as the fixture: ฿33,180 of sales and ฿1,500 of verified wages.

## 2. Review: `review.py`

```python
reviews = review_payments(accepted_sales, audit, d.trade_summaries, d.coverage, d.roster, as_of,
                          pattern_flags=flags)   # flags from mixed accounts, optional
```

A shop is referred when there's a false sale claim, a gaming flag, or one business buyer over 50% of sales **and** a final-14-day surge over 2× (seasonally adjusted, 28+ earlier covered days). Columns: `review_required`, `review_reasons` (show to the lender), `top_business_buyer_share`, `final14_to_baseline_ratio`, `measurement_notes`. Seeded result: only S02 and S08 are referred.

`covered_daily(accepted_sales, coverage, as_of)` gives the daily history (closures 0, uncovered days absent). **Yash**, use this so review and features agree.

## 3. Bills: `obligations.py`

**I collect and verify; Yash judges regularity.**

```python
checked = verify_bills(d.business_bills, d.roster)      # one row per bill, for Yash
yash_input = checked[checked["verified"]]               # due_date and paid_date included
```

| Bill | Bangkok, Nonthaburi, Samut Prakan | Elsewhere |
|---|---|---|
| Electricity | MEA (การไฟฟ้านครหลวง) | PEA (การไฟฟ้าส่วนภูมิภาค) |
| Water | MWA (การประปานครหลวง) | PWA (การประปาส่วนภูมิภาค) |
| Stall rent | Not a utility: payee recorded, no government check | |

A bill is `verified` only if the payee is the right utility for the shop's area **and** the account is in the shop's name. `payee_check` is `pass`, `fail`, `missing` or `not_applicable`, and `check_reason` says why.

`assess_obligations(bills, liabilities, roster, as_of)` gives per-shop `bills_supplied, bills_verified, bills_rejected`, plus **existing business loans** (`existing_repayments_thb`, `outstanding_business_debt_thb`, `informal_debt_thb`, `liabilities`). Declared loans count the same as verified ones.

## 4. Collateral: `collateral.py`

The vendor enters each asset with a few details. A **basic depreciation model** gives a rough estimate, not a valuation.

```python
register = assess_assets(asset_claims, asset_evidence, roster=d.roster, applications=d.applications)
totals = collateral_summary(register)
```

| Asset | Details to ask for | Estimate | Lendable share |
|---|---|---|---|
| House, shophouse | Floor area (sq ft or m²), age, optional plot size (sq wah) | Area × build cost (฿15,000/m² house), −2%/year, never below 30%, plus land | 60% |
| Condo | Floor area, age | Area × ฿60,000/m², −1.5%/year, never below 40% | 60% |
| Land | Plot size (sq wah, or m² ÷ 4) | Size × ฿60,000 (Bangkok) or ฿8,000 (provincial) per sq wah | 60% |
| Motorbike, car, pickup | Purchase price, age | −15%/year, never below 10% | 50% |
| Freezer, oven, cart, mixer… | Purchase price, age, condition | Straight line over useful life (5–10 years) to 10% | 30% |
| Gold | Weight in baht-weight | Weight × ฿45,000 | 80% |

Condition: good ×1.0, fair ×0.85, poor ×0.6. Missing price or age falls back to a typical value and says so in `notes`. **All prices are demo assumptions.** Label them on screen.

Example: a 2,400 sq ft house, 10 years old, comes to about ฿2.7m estimated and ฿1.6m lendable.

| `collateral_status` | Meaning |
|---|---|
| `eligible` | Ownership document matches, no lien |
| `eligible_pending_lien_check` | Ownership document matches, lien unknown |
| `needs_ownership_document` | Claimed as owned, no matching document |
| `not_owned` | Leased or someone else's |
| `already_pledged` | Evidence shows an existing lien |
| `financed_by_this_loan` | The item this loan buys can't also secure it |
| `too_small` | Lendable value under ฿2,000 |
| `needs_details` | Not enough details to estimate |

Collateral stays outside the score and the automatic offer. The lender decides.

## 5. Loan offer: `policy.py`

```python
seasonal = seasonal_receipts(covered_daily(accepted, d.coverage, as_of), d.roster)
obligations = assess_obligations(d.business_bills, d.business_liabilities, d.roster, as_of)
assessments = assess_offers(features, scores, reviews, obligations, seasonal, d.applications)
portfolio = summarise_portfolio(assessments, vendor_ids=d.scenario_ids)
```

`scores` needs `vendor_id, score, pd_demo`. Status order: `insufficient_history` → `manual_review` → `no_offer` (band D, no budget left after existing loans, or a refinance that can't clear the balance) → `illustrative_offer`. Bands: A ≥ 750 at 12%, B ≥ 650 at 15%, C ≥ 550 at 18%. 12 months, no fees. Principal = the smallest of the request, the band cap (1.00/0.75/0.50 × quiet-month receipts) and what the budget affords.

With a placeholder score of 780: Somchai ฿12,000 at **฿1,066.19/month**. Kanya refinances ฿10,000 at **฿888.49/month instead of ฿2,500 to the informal lender**. Lek gets no offer because his loan uses his whole budget. Mali and River go to review. Noi has insufficient history.

## What I need from others

- **Diya:**
  - Add a `payee` field to bills (e.g. `MEA` for Dao's electricity). Without it, no bill can be verified, so S06 currently shows 0 of 7 verified.
  - Add mixed-account data in the account-transactions shape in MASTER.md, with declared counterparties. Include a verified employer, a friend posing as one, and a vendor with no merchant QR. `tests/test_mixed_accounts.py` has a small stand-in you can copy.
  - Add asset details (size, age, price) to S09's claims.
- **Yash:**
  - Stack `accepted_sales` and the mixed-account `income` for features.
  - Judge regularity from `verify_bills(...)` rows where `verified` is true.
  - Use `covered_daily` for the daily history.
- **Adi:**
  - Assets tab fields: type, size (sq ft or m²), plot size, age or year, purchase price, condition, gold weight.
  - "Who pays you?" tab where the vendor declares an employer, family or supplier and can upload employer proof.
  - Bills tab with the payee.
- **Karma:**
  - Call `classify_mixed_account` for accounts without merchant records and pass its `flags` into `review_payments`.
  - Keep the 500 training shops out of the portfolio.
  - `requirements.txt` needs pandas, NumPy and scikit-learn.

## Checks that pass

91 tests, including Diya's (4 integration tests skip until `pipeline.py` lands). Highlights: River tea shop variants, Somchai's payment to the satang, MEA vs PEA by area, a friend posing as an employer caught by the round-trip check, unverified wages held back, a cart can't secure its own loan, and "car" isn't mistaken for "cart".
