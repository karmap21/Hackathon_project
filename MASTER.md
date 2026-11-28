# VendorCredit | Hackathon master plan

**Team:** The Claudians of the Galaxy · **Track 2:** Financial Inclusion · **28 November 2026, Imperial College London.** VendorCredit is the working title. This file describes the intended build. Update shared decisions here when accepting a change to scope, ownership or data format.

## Product boundary

**The shared UI is Adi’s merchant app with Home, Evidence and Profile. The live demo finishes on the merchant’s report.** Lender review is a downstream use of the report. Earlier lender-screen designs below are outside the live demo. The temporary UI score is for layout testing only. Karma will connect Yash’s business-only score before presenting model results. The demo simulates PromptPay QR merchant receipts. Rishabh pulls synthetic merchant settlements and mixed-account inflows, distinguishes business sales from personal transfers, and passes only accepted business sales to Yash. Fraud review uses evidence of conflicting sale claims. Yash calculates the business score from accepted receipts and coverage. Rishabh records evidence for business-owned collateral separately for lender review. Rishabh also assesses the shop's **business obligations** (bills paid by the shop and its existing business loans) and applies a **seasonal profile for the stall type** to affordability and review.

Use fictional shop names. Exclude owner identities, customer identities, personal account numbers, household spending, personal debts, health information and **criminal records** throughout the pipeline. **Salaries count only as verified wages:** Rishabh's `mixed_accounts.py` labels pay from a verified employer as `wage_income`, and the score treats it like any other income stream. Unverified or self-declared salaries stay out. Business receipts, verified wages, business bills, business liabilities and statement coverage are sufficient for this prototype. Criminal records are excluded deliberately: Thailand's PDPA treats them as sensitive personal data, they describe the owner rather than the shop, and screening on them works against the inclusion goal. A business registration or stall-permit check is the proposed substitute (stretch).

## What a vendor can do

Somchai runs a Bangkok noodle stall. A new cart costs money up front. He can show months of QR receipts, but he has no payslip to hand a loan officer. **Our pitch is that Somchai can turn his sales history into an explained credit profile, choose to share it, and see what a lender might offer.** He should leave the demo knowing what evidence helped him and what a monthly payment would cost.

The vendor is the primary user. A loan officer is the second user and a prospective buyer of the assessment service. The business hypothesis is that a licensed lender would pay to spend less time reconstructing a small merchant's cash flow. A pilot would measure time per review, the share of thin-file applicants a reviewer can assess, and whether vendors understand the quoted repayment. Longer-term evidence would include repayment outcomes and the cost of credit actually obtained.

**Business model and licensing (proposed by Yash).** The vendor requests their own profile and chooses which licensed lender to share it with. The lender pays per assessment. We create each score for one vendor with that vendor's consent and do not run a database lenders can search, which keeps us out of credit-bureau territory under the Credit Information Business Act. We never lend ourselves, so no Bank of Thailand lending licence is needed. The score is a separate VendorCredit cash-flow score, not an NCB score, and is labelled that way everywhere. PDPA consent and data-processing terms still apply. This is our working reading, not legal advice. Confirm it with a mentor.

**Lead the demo with the merchant’s evidence and finish on their report.** Show which sales qualify, then add a personal transfer to the same store. The classification explains the exclusion and the business score stays the same. Quote an offer only if the integrated backend produces it for the displayed store.

## What the research changes

- **Why this user:** OECD identifies incomplete financial records, lack of collateral and the cost of assessing small loans as barriers in Thailand. Outstanding commercial-bank SME loans fell 3.11% in 2024 to THB 3.08 trillion. Use this as context. The statistic covers SMEs broadly and gives no count of Bangkok vendors refused credit. [OECD Thailand country profile](https://www.oecd.org/en/publications/financing-smes-and-entrepreneurs-2026_bb7fc5c4-en/thailand_82ede51e-en.html)
- **Why this experience:** The team's brief identifies Mae Manee and Ascend Nano as examples of merchant or wallet-based lending. The proposed distinction is visible in one interaction: the vendor can inspect a dated summary and choose to give the same evidence to another reviewer. Demonstrate that with a downloadable sample profile. Acceptance by any particular lender remains an open question. See team brief, pp. 5–9 and 15–16.
- **Where data could come from:** Start with a bundled synthetic merchant statement in a documented CSV shape. A pilot could test vendor-supplied statements with a partner lender. The Bank of Thailand's Your Data initiative is relevant to future permissioned sharing. Provider eligibility, field availability and verification would need confirmation with the partner. [Bank of Thailand, Open Data](https://www.bot.or.th/en/financial-innovation/digital-finance/open-data.html)
- **Where the evidence ends:** QR receipts capture only part of a cash business. Personal transfers can look like sales, fixed menu prices can produce round amounts, and gross receipts omit costs and existing debt. Show the coverage period, source and assumptions wherever an offer appears. Keep adoption figures, informal interest rates and market-size estimates in the research notes until the pitch owner verifies their date, denominator and original source.

## Deliverables and priorities

| Priority | Working experience | Acceptance on the demo laptop |
|---|---|---|
| Core | Vendor chooses a fictional stall, opens six months of receipts and gets an explained demo score | Chart, band and up to three plain-language reasons agree with the selected vendor's data |
| Core | Vendor sees an illustrative working-capital offer or a specific next step | Amount, term, rate basis and estimated monthly repayment appear together, or the screen explains the review outcome |
| Core | Lender inspects business assets offered for collateral | Show ownership status and evidence for each existing asset. Collateral is outside the cash-flow score and automatic offer |
| Core | Lender reviews sample applicants, sees unusual patterns and a portfolio summary | Selecting a row opens its evidence. A review case contributes zero to offered exposure |
| Core | Lender sees the shop's existing business loans and verified bills | Existing repayments reduce the available budget before any offer. Rishabh verifies each bill was paid to the right government utility in the shop's name. Yash's scoring system judges payment regularity |
| Core | Mixed personal accounts are split into business and personal money | Customer sales and verified wages count as income. Family, friends, own-account moves and loans do not. Money sent back to the payer, a large new regular payer and a declared employer that doesn't pay like one refer the case for review |
| Core | Vendor enters assets and sees a rough collateral estimate | Depreciation estimate, lendable value and status per asset, labelled as an estimate. Outside the score and automatic offer |
| Core | Offer reflects the stall type's quiet season | The band cap uses estimated low-season monthly receipts. An expected seasonal dip alone does not trigger review |
| Stretch | Vendor refinances an informal loan | A refinance application releases the old repayment and shows old and new monthly payments side by side |
| Stretch | Lender sees whether the business registration or stall permit is supported | Shown as evidence only. Outside the score and automatic pricing |
| Core | Vendor previews and downloads a portable profile | File includes date, coverage, score, reasons, source and synthetic-data label. Payer-level records stay out of the export |
| Stretch | Vendor experiencing a sudden sales drop requests a payment-pause review | Show a separate servicing scenario on an existing mock loan. The vendor can request help without disclosing a diagnosis |
| After the event | Verified statements, additional channels, partner underwriting, model validation | Pilot with consenting vendors and a licensed partner before making claims about eligibility or savings |

## App architecture

Build a **local Python modular monolith** with pandas, NumPy, scikit-learn, Streamlit and Plotly on Python 3.11+. Ship logistic regression first. Consider gradient boosting or SHAP once the basic flow works. Streamlit handles interaction. The backend owns every score, decision, payment and export. The same seeded inputs drive the complete demo offline. Karma owns the shared repository and the final merge. [Team repository](https://github.com/karmap21/Hackathon_project)

### System schematic

```mermaid
flowchart TD
    D["Diya · seeded inflows, sale evidence, asset claims, bills and liabilities"]
    G["Rishabh · import and classify transactions"]
    A["Rishabh · verify business asset ownership"]
    O["Rishabh · obligations.py<br/>bills and existing business loans"]
    S["Rishabh · seasonality.py<br/>stall-type seasonal profile"]
    D --> G
    D --> A
    D --> O
    O -->|existing repayments, bill record| L
    S -->|low-season receipts| L
    S -->|seasonal adjustment| R
    O --> P
    F["Yash · features.py<br/>covered days and cycle-aware regularity"]
    T["Training labels only<br/>evaluation of the fixed weights"]
    M["Yash · model.py<br/>points scorecard, demo PD, measured reasons"]
    R["Rishabh · review.py<br/>exceptions and supporting measurements"]
    L["Rishabh · policy.py<br/>affordability, terms and review decisions"]
    P["Karma · pipeline.py<br/>join results by ID and build screen data"]
    E["Karma · export.py<br/>dated, downloadable summary"]
    U["Adi · app.py and views/<br/>Merchant and lender workspaces"]
    G -->|accepted business sales| F --> M --> L
    F -->|daily history| S
    T --> M
    G -->|classification audit| R --> L
    A -->|collateral register| P
    D --> L
    F --> P
    M --> P
    R --> P
    L --> P
    P --> U
    P --> E --> U
```

### Modules and deliverables

Each owner develops on their own branch. The table defines the planned files. The deck and master plan are already available.

| Owner and paths | Public interface and responsibility | Ready for integration when |
|---|---|---|
| Diya · `src/data.py`, `src/scenarios.py`, `data/` | `load_fixtures(seed=42)` returns roster, raw synthetic inflows, sale evidence, asset claims, asset evidence, trade summaries, coverage, business applications, business bills, business liabilities, training labels and scenario IDs. Scenario sales follow the stall type's seasonal profile. Deterministic generator with six months of history where applicable | Same seed reproduces stable demo IDs. Dates, duplicates and foreign keys pass validation |
| Rishabh · `src/ingest.py`, `src/classify.py` | `classify_receipts(raw_inflows, sale_evidence)` matches records, deduplicates and returns `accepted_sales, classification_audit` | A personal transfer labelled as a sale cannot raise the score. An ordinary personal transfer alone does not trigger fraud review |
| Rishabh · `src/mixed_accounts.py` | `classify_mixed_account(transactions, declared_counterparties, as_of)` classifies each counterparty on a personal account, then returns an income ledger (`business_sale`, `wage_income`, same shape as accepted sales), a business-expense ledger, an audit, a pseudonymous counterparty table and gaming flags for `review.py` | Wages count only from a verified employer. A friend posing as an employer, money sent back to the payer and a large new regular payer are flagged. Small one-off payers count as customers |
| Rishabh · `src/collateral.py` | `assess_assets(asset_claims, asset_evidence, roster, applications)` matches ownership evidence, estimates value with a basic depreciation model and returns lendable value and collateral status per asset. `collateral_summary(register)` totals per shop | Rented equipment and unsupported claims are separated from assets with supported ownership. The item being financed cannot secure its own loan |
| Yash · `src/features.py` | `build_features(roster, accepted_sales, coverage, as_of, months=6)` returns daily history and one feature row per ID, including the shop's income cycle, period coverage and period variation. Eligible income types are `business_sale`, `harvest_payment` and `wage_income` (verified employers only, from Rishabh's mixed_accounts.py). Business transactions come from Rishabh (`classify_receipts`, or `classify_mixed_account` for personal accounts). `summarise_bills(bills, as_of)` judges bill punctuality from the due and paid dates in Adi's `views/verify.bill_rows()` | Covered zero-sales days are zero. Missing days remain unknown. A weekly closure or an expected seasonal dip does not count as irregular |
| Yash · `src/model.py` | Fixed-weight points scorecard. `train_model(features, labels, seed, bills=None)` keeps the planned interface, fits nothing and returns the scorecard plus AUC against the synthetic labels. `score_vendors(model, features, bills=None)` returns a score row per ID, up to three measured reasons and the points breakdown | Unscorable rows have null score and PD and an empty reasons list. Named demo cases never enter evaluation. Missing bills are left out and the other weights scaled up, never counted as zero |
| Rishabh · `src/review.py` | `review_payments(accepted_sales, classification_audit, trade_summaries, coverage, roster, as_of)` returns one row per ID with review flag, measurements and reasons. The surge ratio uses seasonally adjusted daily receipts | The wholesale-buyer concentration example triggers review and a menu of fixed prices alone does not. An expected seasonal change alone does not |
| Rishabh · `src/obligations.py` | `verify_bills(bills, roster)` returns one row per bill with payee and account-name checks and the due and paid dates **for Yash**. `assess_obligations(bills, liabilities, roster, as_of)` returns per-shop bill counts (supplied, verified, rejected), existing monthly business repayments, outstanding business debt and a liability list | Electricity must be paid to MEA or PEA, water to MWA or PWA (live demo: no area check). Bills not in the shop's name are rejected. Declared but unverified loans still count against the budget |
| Yash · bill regularity | Judges payment regularity from Rishabh's verified bill records | Only `verified = true` rows are used |
| Rishabh · `src/seasonality.py` | `SEASONAL_PROFILES` (stall type → 12 monthly indices, demo assumptions) and `seasonal_receipts(daily, roster, coverage)` returns `seasonal_baseline_thb` and `low_season_monthly_receipts_thb` per ID, plus a daily seasonal index for review | Flat profile reproduces the unadjusted figures. Unknown stall type falls back to flat. Fewer than one wholly covered month gives null |
| Rishabh · `src/policy.py` | `assess_offers(features, scores, reviews, obligations, seasonal, applications, policy)` applies status precedence, subtracts existing repayments from the budget, applies the low-season cap, computes affordable principal, repayments and loss. `summarise_portfolio(assessments)` aggregates the demo scenario IDs only | No offer on review, short history or zero available budget. A worked payment matches to the satang |
| Karma · `src/pipeline.py`, `src/export.py` | `load_demo(seed=42, as_of="2026-10-31")` orchestrates modules and returns `DemoData(roster, daily, assessments, portfolio, collateral)`. `export_profile(assessment)` returns UTF-8 human-readable summary bytes | One-to-one joins preserve every applicant. Both screens and the download agree for the selected ID |
| Adi · `app.py`, `views/` | Build navigation, charts, readable loan terms, status-specific next steps and download action. Consume only `load_demo` and `export_profile` | Switching stores or workspaces updates the entire screen. Keyboard selection and projector-sized text work on the pitching laptop |
| Karma · `requirements.txt`, `README.md`, `tests/test_integration.py` | Pin tested versions, document startup, review PRs, assemble demo and submit. Module owners add their own targeted tests | Fresh checkout runs with the agreed seed. Every expected scenario outcome passes on the integrated branch |
| Rishabh · `pitch/VendorCredit.pptx` | Own deck accuracy and final edit. Adi supplies screenshots, Yash verifies model wording, Diya verifies fixture facts and Karma supplies Codex evidence | Reconcile every figure against the running demo and complete a timed rehearsal |
| Rishabh · optional `src/registration.py` | Match a fictional business registration or stall permit to the shop and report `supported`, `expired` or `missing` | Shown to the lender only. Never uses owner identity or criminal records |
| Diya with Rishabh · optional `src/shock.py` | Detect a recent drop on an existing fictional loan and let the user request a servicing review | Core demo already passes. Request does not alter an origination decision or infer illness |
| Karma with Rishabh · optional `src/coach.py` | The Thai/English coach takes a question, locale and approved shop-level summary and explains the existing result. The model and policy modules retain sole ownership of scores and terms | Answer “Why did the shop get this result?” from the supplied reasons. Keep raw transactions out of prompts. Use offline sample explanations for the demo and keep any API key outside Git |

Planned launch commands after the modules land are `python -m pip install -r requirements.txt` and `python -m streamlit run app.py`. Karma caches the seeded pipeline by seed, as-of date and policy version. Adi can start with a tiny `DemoData` fixture matching this contract while the other branches are underway.

### Agreed data route for uploads (one path, no shortcuts)

**Adi reads → Rishabh decides what counts → Yash scores.** Nothing goes from Adi's reader straight to Yash's scorer, so every document passes one set of checks and is counted once.

| Upload | 1. Adi reads (`views/verify.py`) | 2. Rishabh decides | 3. Yash scores |
|---|---|---|---|
| Bill PDF | `check_pdf()`: readable bill, right name, dates. `bill_rows(proofs, vendor_id)` gives one row per bill month | `verify_bills(rows, roster)`: paid to the right kind of government utility (MEA/PEA for electricity, MWA/PWA for water), account in the shop's name. Live demo: no area check and no duplicate removal | `score_vendors(card, features, bills=<Rishabh's verify_bills output>)`. Adi's own `verified`, `on_time` and `days_late` are not used |
| Bank statement PDF | `check_pdf()`: readable statement, right name, 3+ months | `read_statement(pdf, vendor_id)` → `classify_mixed_account(...)`: sales, verified wages, personal money, gaming flags. `result.issues` goes to review when the statement isn't trustworthy | `build_features(...)` on Rishabh's income rows only |
| Merchant QR records | n/a | `classify_receipts(...)`: business sales vs personal transfers | `build_features(...)` on Rishabh's accepted sales |

Karma's pipeline wires it exactly like this:

```python
bills = verify_bills(bill_rows(proofs, vendor_id), roster)      # never bill_rows() alone
scores = score_vendors(card, features, bills)
```

The "personal transfers excluded" figure on Adi's screens comes from Rishabh's classifier output, not from keyword counting, so the vendor and the lender see the same number.

### Shared data contract

Use `vendor_id` as the stable synthetic business applicant key throughout the prototype. All currency fields are THB. Dates use ISO local calendar dates. Ratios and nominal annual rates are decimals. Each per-applicant output has one row for every rostered ID. The daily history has one row per ID and calendar date within the observation window.

| Table | Required fields and rules |
|---|---|
| Roster | `vendor_id, store_name, stall_type, district`. Synthetic IDs and display information |
| Raw synthetic inflows → Rishabh | `tx_id, vendor_id, date, amount, claimed_type, source_channel, evidence_ref`. Match a merchant settlement or linked sale record on shop, reference and amount. Keep hidden scenario truth exclusively in Diya’s tests |
| Accepted sales → Yash | `tx_id, vendor_id, date, amount, source_type`. One row per accepted income item with positive THB amount. The demo uses `source_type=business_sale`. `harvest_payment` is also accepted, so seasonal earners use the same schema ("income streams"). `wage_income` is accepted only from Rishabh's mixed-account classifier, which emits it solely for verified employers. Any other label, such as `salary`, is rejected. Use this interface for both training and inference. A shop’s own description alone is insufficient |
| Classification audit → review | Transaction ID, shop ID, classification (`business_sale`, `personal_transfer` or `unresolved`), reason and conflicting-claim flag. Exclude personal and unresolved rows from sales. Refer a claimed sale contradicted by source evidence. The lender sees aggregate reasons |
| Collateral register → lender | `vendor_id, asset_id, asset_type, category, verification_status, encumbrance_status, estimated_value_thb, lendable_value_thb, loan_to_value, collateral_status, valuation_basis, notes`. Distinguish `supported_owned`, `leased_or_third_party` and `unverified`. The estimate is a basic depreciation model with demo prices, never a valuation. Unknown liens remain unknown and the lender makes the final decision. Collateral stays outside scoring and automatic pricing |
| Trade summaries | `vendor_id, period_start, period_end, top_business_buyer_share`. Synthetic merchant-level share of sales to the largest commercial buyer in the assessment window. No buyer records or identifiers. Missing concentration is unknown |
| Coverage | `vendor_id, coverage_start, coverage_end`, inclusive. Dates outside the statement window are unknown. For the MVP fixtures, each statement covers one contiguous interval |
| Applications | `vendor_id, purpose, requested_thb, monthly_payment_budget_thb, refinance_liability_id`. Budget is a fictional input after business operating costs (including utility bills and stall rent) and trading reserves, **before** existing business loan repayments. Policy subtracts those repayments explicitly. `refinance_liability_id` is null unless the purpose is refinancing |
| Business bills | `vendor_id, bill_id, bill_type, period, due_date, paid_date, amount_thb, payee, account_matches_shop, evidence_ref`. Types are `electricity`, `water` and `stall_rent`. **`payee`** is the biller name or code (MEA, PEA, MWA, PWA, or the Thai name). Unpaid bills have null `paid_date`. Rishabh verifies payee and account name; Yash judges regularity. Bills are not a second deduction from the budget, because the budget is already after operating costs |
| Account transactions (mixed personal accounts) | `tx_id, vendor_id, date, direction (in/out), amount, counterparty_ref, counterparty_kind, memo`. `counterparty_ref` is a pseudonymous hash, never a name. `counterparty_kind` is `personal`, `merchant`, `biller`, `lender` or `own_account` as reported by the bank |
| Declared counterparties | `vendor_id, counterparty_ref, declared_role, verification_status`. Roles: `customer, employer, supplier, staff, family, own_account, lender`. Entered by the vendor in the app. `verified` needs supporting evidence (for example an employer letter or social security record) |
| Asset claims (vendor input) | `vendor_id, asset_id, asset_type, ownership_claim, evidence_ref` plus optional details: `size_sqft` or `size_sqm`, `land_sqwah`, `age_years` or `purchase_year`, `purchase_price_thb`, `condition` (good/fair/poor), `weight_baht` for gold, `financed_by_this_loan` |
| Business liabilities | `vendor_id, liability_id, lender_type, monthly_repayment_thb, outstanding_thb, verification_status, evidence_ref`. Lender types are `bank`, `non_bank` and `informal`. Status is `verified` or `declared`. Business borrowing only, never personal or household debt |
| Seasonal profiles | Stall type → indices for months 1–12, mean 1.0, owned by Rishabh as demo assumptions (for example juice and ice drinks lower in the rainy season, flowers higher around festivals). Shown to the lender as an assumption, never as observed data |
| Training labels | `vendor_id, defaulted` over the following 12 months, used only to evaluate the fixed scorecard weights. Scenario IDs and types are excluded from model features |
| Daily / features | Daily rows carry `vendor_id, date, gross_receipts_thb, covered`. Feature rows carry the scored measures `cycle, typical_gap_days, cycles_observed, periods_with_income, period_coverage, period_variation, covered_days, history_sufficient` plus the unscored contract columns `avg_daily_income, volatility_ratio, income_trend, active_days_pct, round_payment_share, monthly_receipts_thb`. Monthly receipts are the mean gross sales over wholly covered calendar months. “Income” in these names means gross observed receipts |
| Score / review | `vendor_id, pd_demo, score, reasons` plus `regularity_points, bills_points, history_points, total_points, weights_used` and `vendor_id, review_required, review_reasons, top_business_buyer_share, final14_to_baseline_ratio`. Ratios are null when unmeasurable. Reason text includes observed quantity and observation period |
| Assessments | Join roster, application, scores and review results to coverage and daily totals. Include `as_of, coverage_start, coverage_end, observed_gross_receipts_thb, source_label` for the export, plus `status, band, principal_thb, annual_rate, term_months, payment_thb, expected_loss_thb, next_step`, plus `existing_repayments_thb, available_budget_thb, bills_counted, bills_on_time_share, low_season_monthly_receipts_thb, refinanced_payment_thb`. Null terms for non-offer rows. The UI reads this result directly |
| Export / portfolio | Export only store name, as-of date, covered dates, synthetic-data label, observed totals, score, reasons, status, illustrative terms, bill-payment record (count, period and on-time share) and total existing business repayments. No individual bills or loan accounts. Portfolio includes counts by status, total principal offered and expected loss on offers |

### Seeded stores and acceptance cases

Diya owns the fixture catalogue. Train on a separate synthetic population (target 500). Run these curated examples through the same fitted pipeline. Expected outcomes below are test targets, not hard-coded UI responses. The common observation window is May–October 2026. Include explicitly covered days with no sales.

| ID and store | Data to generate | Behaviour the team checks |
|---|---|---|
| S01 · Somchai’s noodle stall | Six months of steady small sales across many payers. Cart costs ฿12,000. Monthly receipts at least ฿24,000, assumed free repayment budget ฿1,500, no existing loans, six electricity bills and six stall-rent bills all paid on time | First illustrative offer. Cart request caps the principal. **Integrated result (28 Nov, Yash's scorecard, no S01 bills in the fixture yet): score 747, band B, ฿1,083.10/month at 15%. Slides use this.** If Diya adds S01's 12 on-time bills, Yash expects 778 (A), giving ฿1,066.19/month at 12%. Update the slides again if that lands |
| S02 · Mali’s flower shop | One wholesale buyer accounts for about 65% of business sales. Mean receipts in the final fortnight exceed twice the earlier daily baseline | Manual review with observed wholesale-buyer share and surge. No principal enters offered exposure |
| S03 · Noi’s juice kiosk | Only 14 days of statement coverage following opening | Insufficient history, null score and invitation to provide earlier records when available |
| S04 · Lek’s repair shop | Six months of varied receipts. Budget ฿1,500 with a verified bank equipment loan repaying ฿1,500/month | Available budget is zero after existing repayments. No offer on affordability grounds, with the loan named in the explanation |
| S05 · Pim’s fixed-price rice stall | Many independent customers buying identical ฿50 portions, steady covered sales | Fixed-price selling alone produces no referral. Score and affordability continue through policy |
| S06 · Dao’s market bakery | Regular stall with one confirmed closure each week, all dates covered. Two of six electricity bills paid late, plus one water bill in a landlord's name | Closure counts as zero receipts. Comparing S03 with S06 exposes missing-history mistakes. Lender sees 4 of 6 counted bills on time and one excluded bill. Score unchanged by bills |
| S08 · River tea shop | Clone the same business sales. Add an ordinary personal transfer and a second transfer claimed as a sale despite contrary source evidence | Both transfers are excluded. Score and reasons match the clean run. The conflicting claim triggers manual review and suppresses the automatic offer |
| S09 · Market catering stall | Existing freezer with matching ownership evidence, rented oven and unsupported equipment claim | Only the freezer has supported ownership. The lender sees all three statuses. The cash-flow score and loan terms stay unchanged |
| S10 · Kanya’s som tam stall | Steady sales. Juice-style rainy-season dip in the seasonal profile. A declared informal loan with ฿10,000 outstanding at ฿2,500/month, and a refinance application for ฿10,000 | Seasonal dip triggers no review. If eligible, the offer shows the old and new monthly payments side by side. Rishabh verifies the figures from the running policy before they reach the deck |
| S07 · Arun’s fruit stand (stretch) | Existing mock loan, established seasonal pattern, abrupt fall over two weeks | Optional payment-pause request routed to servicing. Display the observed change and let the vendor explain |

Demo defaults to test together: require at least 90 covered calendar days and positive observed receipts to score. For the review fixture, use largest commercial buyer’s share above 50% together with a final 14-day mean above twice the earlier covered-day mean, with at least 28 earlier covered days and a positive baseline. Expose each measurement to the reviewer. Treat thresholds as demo settings.

### Scoring, explanations and decision order

**Decision (Yash): a fixed-weight points scorecard replaces logistic regression.** With only synthetic default labels, a fitted model would mostly learn back the generator's own rules. Fixed, explained weights are more honest and easier to pitch. Details and worked examples are in [docs/YASH_SCORING.md](docs/YASH_SCORING.md).

1. Aggregate by vendor and calendar day. Include confirmed zero-sales days in the observation window. Identify missing statement coverage separately. **Judge each shop against its own cycle, not the calendar.** The typical gap between income days sets the cycle: weekly (up to 7 days), monthly (up to 35) or per payment (longer, for example a harvest). Period coverage is the share of whole cycles with income. Period variation is the standard deviation divided by the mean of cycle totals, after dividing by the stall type's seasonal index. A weekly closure or an expected rainy-season dip is therefore not irregular. When a shop has more than one income stream (for example daily sales and a monthly verified wage), each stream is measured on its own cycle and the results are combined by income share, so a monthly salary does not make weekly totals look erratic. Zero denominators produce an unavailable measure.
2. **Points.** Each measure becomes 0–100 points on a straight line between a worst and a best anchor: `points = 100 * (value - worst) / (best - worst)`, capped to 0–100. Regularity (weight 50%) is the mean of period coverage (0% → 0, 100% → 100) and period variation (100% → 0, 0% → 100). Bills (30%) are Rishabh's on-time share (0% → 0, 100% → 100) and need at least 3 counted shop bills. History (20%) is covered days (90 → 0, 365 → 100). A factor that cannot be measured is dropped and the remaining weights are rescaled to sum to 1. **Income level and income trend are not scored.** The score measures reliability, and affordability decides the amount. Criminal records, salaries and owner identity are never inputs.
3. For sufficient histories (at least 90 covered days, positive income and at least two cycles), `total = Σ weight × points`, `score = round(300 + 5.5 * total)` and `pd_demo = 1 - total / 100`, so `score = round(850 - 550 * pd_demo)` still holds. The weights are judgement calls, not validated on repayments. `train_model` reports their AUC against the synthetic labels as a sanity check only. Each factor gets one reason sentence with its measured quantity and period, such as “Income came in during 25 of 25 full weeks (4 May 2026 to 25 Oct 2026)”.
4. Evaluate insufficient coverage first, unusual patterns second, score band third. Proposed statuses are `insufficient_history`, `manual_review`, `no_offer` and `illustrative_offer`. Each status has a next step. Missing evidence invites more records. Review invites an explanation of the flagged activity. Neither generates an automatic amount.
5. Refer a contradicted business-sale claim independently. Also refer when both the commercial buyer share and fortnight surge cross the thresholds in the scenario section. Show both measurements and their periods. When a measure is missing, display its availability and avoid treating it as zero.

### Loan policy for the synthetic examples

Rishabh owns all amounts and rates below. They are illustrative design assumptions, not advertised Thai lending products. Use a 12-month amortizing term, no fees and nominal annual rates A 12%, B 15%, C 18%. A/B/C retain the original monthly receipts caps of 1.00/0.75/0.50 at scores 750/650/550 respectively. D covers scores below 550. Apply insufficient history, then manual review, then score and affordability gates. D or zero available budget gives `no_offer`.

**Existing loans.** `existing_repayments_thb` is the sum of `monthly_repayment_thb` over the shop's business liabilities, verified or declared. If the application refinances a liability, that liability's repayment is released. `available_budget_thb = max(0, monthly_payment_budget_thb - existing_repayments_thb + released_repayment_thb)`. For a refinance, the requested principal is the outstanding balance and `refinanced_payment_thb` shows the old repayment beside the new one. The lender also sees `existing_repayments_thb / monthly_receipts_thb` as a debt-service measure.

**Seasonality.** For each wholly covered month, divide receipts by the stall type's index for that month. `seasonal_baseline_thb` is the mean of those adjusted months, and `low_season_monthly_receipts_thb = seasonal_baseline_thb * min(index over all 12 months)`. The A/B/C caps multiply low-season receipts instead of raw monthly receipts, so the payment stays affordable in the quiet months. A flat profile (all 1.0) gives the original cap.

**Bills.** Bill payment dates come from **Adi's app**: `views/verify.bill_rows()` reads the due and paid dates off each uploaded bill proof and marks whether the proof passed its checks. A bill counts only if `verified` is true and `account_matches_shop` is true. Business transactions still come from Rishabh. **Yash judges punctuality and it is 30% of the score** when a shop has at least 3 verified bills. Credit per bill: paid by the due date 1, 1–29 days late (or unpaid and under 30 days overdue) 0.5, 30+ days late or unpaid 0. Bills due in the last 3 months count double. With fewer bills the factor is left out and the other weights rescaled. Bills still do not change terms directly. The S06 check "score unchanged by bills" no longer holds: Dao's two slightly late bills give 83 of 100 bill points. Diya's training population has no bills yet, so the AUC check covers regularity and history only.

Let `r = annual_rate / 12` and `n = term_months`. The affordable principal equals `available_budget_thb * (1 - (1+r)**(-n)) / r`. Use the smallest of requested principal, band cap and affordable principal. Monthly payment is `principal * r / (1 - (1+r)**(-n))`. At zero interest, affordable principal equals budget times term and monthly payment equals principal divided by term. Round display amounts to two decimals. At the A example rate, ฿12,000 over 12 months gives ฿1,066.19 per month. Show the assumed budget next to the payment.

For a hypothetical fully drawn offer, `expected_loss_thb = pd_demo * principal_thb * loss_given_default`. Use a visible example LGD of 50% and the same 12-month horizon as the target. Sum only offered principals and their expected losses. A flagged applicant contributes zero exposure to the portfolio.

## Team assignments and merge sequence

| Person | Build responsibility | First handoff | Pitch responsibility |
|---|---|---|---|
| **Karma · Codex** | Project lead, backend pipeline, profile export, integration tests, release and submission | Publish the common contract and a tiny ready-to-render result for Adi | Explain Codex contribution and close with the pilot ask |
| **Adi · Claude Code** | Shared merchant UI and UX for Home, Evidence and Profile | Build screens against the backend result and share empty and populated states | Drive the laptop and show the merchant report |
| **Rishabh · Claude Code** | Data intake, business/personal classification, fraud checks, business bill and existing-loan assessment, stall-type seasonality, collateral evidence and downstream loan policy | Send accepted sales and coverage to Yash. Verify which bills belong to the shop and report the on-time record as lender evidence. Subtract existing business repayments from the budget and apply the low-season cap. Send review reasons, obligations, collateral register and indicative terms to Karma | Own the deck, introduce the vendor problem and explain which receipts count |
| **Yash · Claude Code** | Features, cash-flow score, demo PD and explanations | Calculate scores from Rishabh’s accepted business data. Verify identical scores and reasons on the clean and mixed versions of a store | Explain the score and the portable profile |
| **Diya · Codex** | Backend generator, synthetic evidence, scenario catalogue and independent regression tests | Publish stable IDs, minimal CSV samples and expected decisions | Explain the lender referral and false-positive control |

1. Start each new task on a short-lived feature branch from the latest `main`. Everyone can push progress to their own branch.
2. Each teammate opens a small PR into `main`, names the test and result, and sends Karma the link when ready. Karma reviews and merges one at a time throughout the day. [Team guide for pushing and merging](CONTRIBUTING.md)
3. Merge fixtures and accepted-sales classification as soon as they work. Yash consumes the accepted rows. Adi owns the shared merchant UI. Karma connects Yash’s score to the merchant report, and Diya tests the same shop with and without a personal transfer.
4. Karma tests the merged revision on the pitching laptop, records its commit, checks deck and repository access, and submits by 17:30. Adi rehearses on that same revision.
5. Karma and Diya each capture a genuine Codex contribution with intent, change, verification and commit when available. The architecture review already caught missing coverage metadata. During coding, record one verified implementation example. Credit Claude Code work to its authors.

Use [CODEX_LOG.md](CODEX_LOG.md) as the shared evidence log from Rishabh's draft. Select up to three genuine examples for the README and pitch notes. Each contributor should be able to explain the code and reproduce the check.

## Checks before feature freeze

- Same seed gives the same three demo cases and scores after restart. Select two different vendors in sequence and check the chart, reasons and export all follow the selection.
- Diya runs the paired S08 store twice. Rishabh excludes all personal and unresolved inflows from the accepted ledger. Yash verifies identical sales features, score, PD and reasons. Karma verifies that a contradicted claim can change the review status and suppress the automatic offer. An ordinary personal transfer alone leaves that status unchanged.
- For S09, check all three ownership states on the lender screen. The new cart being financed cannot count as existing collateral.
- Reject duplicate transaction IDs or missing vendor references before aggregation. A business with zero receipts can still open the app and get a next step.
- For scores 549/550, 649/650 and 749/750, verify the adjacent bands. A flagged high scorer gets manual review. Neither review nor missing history produces an offer or expected loss in portfolio totals.
- For S04, the named existing loan reduces the available budget to zero. For S10, the refinanced loan's repayment is released and old and new payments both appear. Declared loans count the same as verified ones.
- For S06, the landlord's water bill is excluded and the on-time share is 4 of 6. A shop with no bills shows "no bills supplied", not 0%.
- With a flat seasonal profile, caps and review ratios equal the unadjusted values. S10's expected dip produces no review. Mali (S02) still triggers review after adjustment.
- Hand-calculate one monthly payment and one expected-loss contribution. Match displayed units, rounding and portfolio totals to these fixtures.
- Open the profile export outside the app. A reviewer should be able to tell whose fictional profile it is, which dates it covers, why the score changed and what limitations apply.
- Run from a fresh checkout on the pitching laptop, rehearse offline, capture backup screenshots and have someone unfamiliar with the code find the run command.

## Event plan and judging

**Briefing confirmed by Karma:** All materials, including the deck and repository, are due by **5:30 pm London time on Saturday 28 November 2026**. Claude Code is permitted alongside Codex as long as the team uses Codex in the build. Karma and Diya are using Codex.

The published finalist format is three minutes plus two minutes of questions. The organisers expect the work to happen during the event and ask teams to disclose an existing startup idea if applicable. [Event brief and submission](https://tsin-openai-hackathon.vercel.app/) · [Organiser's registration listing](https://luma.com/pq9gt2z0) · [TSIN portal supplied by the team](https://tsin-global.com/codex-hackathon)

| Internal milestone | Evidence to have in hand |
|---|---|
| 11:00–11:30 | Karma publishes interfaces and example rows. Diya starts the generator. Everyone opens their branch |
| By 13:00 | One seeded vendor passes from CSV through features and scoring to a visible result on the demo laptop |
| By 14:30 | Adi has both screens, Rishabh has payment terms and Diya has the manual-review fixture. Karma integrates the first complete case |
| 13:30–15:30 mentor window | Rishabh brings the demo to the assigned 15-minute slot. Ask which business records a reviewer would trust and which decision the portable profile would speed up |
| 15:00 scope check | Karma moves unfinished stretch work out of the live demo if it threatens the core flow |
| By the 15:30 pitch workshop | Both views, one illustrative offer, one referred case, first deck draft |
| Proposed 16:45 feature freeze | Verified fixtures, timed pitch, screenshots and Codex examples. Cut shock, advanced model and extra channels first |
| 16:45–17:10 | Rehearse with one driver. Adi records a short offline demo, Rishabh checks the deck, and Karma finishes the README |
| 17:10 handoff · 17:20 target submission | Check both links from a second account or signed-out window as applicable. Karma submits with a ten-minute buffer before the 17:30 deadline |

| Judging criterion | Weight | Evidence to put in front of the judges |
|---|---:|---|
| Real-world impact | 20% | A specific purchase, the documentation hurdle and a measurable pilot outcome |
| Innovation and creativity | 20% | Vendor reviews and takes a dated explanation to a lender of their choice |
| Use of Codex | 20% | One specific build or debugging example with a visible change and a human verification |
| Technical implementation | 20% | Same receipts drive the chart, score, review gate and portfolio. Show a challenging second case |
| Pitch and communication | 20% | Four rehearsed handoffs with one laptop driver, readable amounts, clear synthetic-data disclosure and a concrete pilot ask |

### Slideshow and live demo

[Offline HTML pitch](pitch/index.html) · [Speaker script](pitch/REHEARSAL.md) · [PowerPoint version](pitch/VendorCredit.pptx). Adi operates slides and localhost throughout. Each person has one continuous speaking segment. For the live portion, keep localhost open on the seeded example before the first slide. Deck slides 2–4 also support the story if the app needs a restart.

| Elapsed | Speaker | Slide or live action |
|---|---|---|
| 0:00–0:30 | Rishabh | Slide 1. Introduce Somchai, the cart and the evidence a loan officer needs |
| 0:30–1:15 | Adi | Slide 2, then localhost. Open the merchant’s Evidence tab and show which receipts qualified |
| 1:15–1:50 | Yash | Slide 3 and profile preview. Explain what is measured, what is simulated, and what the vendor can take away |
| 1:50–2:20 | Diya | Slide 4. Compare clean and mixed versions of the same shop, explain the excluded transfer and finish the live demo on the merchant report |
| 2:20–3:00 | Karma | Slide 5. Give the verified Codex example, name the first pilot measurements and ask for a lender partner |

Before freeze, Rishabh reconciles the slide figures to the running model. Adi captures the two real screens. Karma checks the portable deck from the submitted revision. The current deck uses worked examples.

**Submission check.** Across the deck and repository, cover the problem, target users, proposed solution, working prototype, use of Codex, potential impact and scalability. Demonstrate scalability concretely: add a merchant-ledger adapter for a second provider, reuse the normalized business schema, then validate scoring and affordability assumptions with each partner. Test this with one licensed lender before expansion. Use a final screenshot or backup recording from the actual build as visual evidence.

## Questions for the first team check-in

- Which licensed lender or mentor can tell Rishabh whether the profile would save time during review?
- Do Diya, Yash, Karma and Adi accept the new bills, liabilities and seasonal-profile tables and the S04/S06/S10 fixture changes? Diya's current generator sets S04's budget to zero, and there is no S10, bills or liabilities yet.
- Would a lender rely on a bill-payment record, and how does it compare with a National Credit Bureau check?
- Karma and Rishabh: accept bills moving into the score (30%) and the points scorecard replacing logistic regression? See [docs/YASH_SCORING.md](docs/YASH_SCORING.md).
- Diya: add one seasonal earner (for example a farmer paid each harvest, 12+ months of coverage) if time allows. Otherwise use it as the scalability example in the pitch.
- Do the example payment assumptions survive Rishabh's review and match what Adi displays?
- Which example from implementation best shows a specific Codex change and a teammate independently checking it?
