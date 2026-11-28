# Synthetic fixture handoff

Run `python3 -m unittest discover -s tests -p test_diya_fixtures.py` from the repository root.

`src.data.load_fixtures(seed=42)` returns named tables as lists of records. Use `pandas.DataFrame(fixtures.raw_inflows)` or the equivalent for each consumer. Use `scenario_ids` to select demo applicants. The roster also includes 500 training shops. Only those shops have fictional subsequent-default labels.

Sale evidence joins on `vendor_id`, `evidence_ref` and `amount`. Evidence types are `merchant_settlement` and `personal_transfer`. Asset evidence joins on `vendor_id`, `asset_id` and `evidence_ref`. Its types are `ownership_document` and `lease_document`. Missing trade concentration and evidence references are null.

The fixture contains `business_bills` and `business_liabilities`. Link a refinancing application to the same shop’s liability by `refinance_liability_id`. The S10 receipt dip uses synthetic monthly multipliers pending comparison with the team’s seasonal profile.

The three River CSVs show five synthetic inflows and the three expected accepted rows. They are an abbreviated sample, independent of the full generated run.

| ID | Expected integrated behavior |
|---|---|
| S01 | Illustrative offer. Request is ฿12,000 and the assumed budget is ฿1,500/month. Confirm fitted band and payment before quoting them. |
| S02 | Manual review. Largest business buyer share is 65%, and final 14-day mean is 3× the earlier mean. Offered exposure is zero. |
| S03 | Insufficient history, with 14 covered days. |
| S04 | A verified ฿1,500/month equipment loan uses the entire assumed repayment budget. |
| S05 | Identical ฿50 sales alone cause no review. |
| S06 | Covered Sundays are zero-sales days. Four of six matched electricity bills are on time. A mismatched water bill is excluded. |
| S08 | Clean, ordinary-transfer and mixed variants contain the same sales. Only the contradicted sale claim triggers referral. Confirm identical features and scores after integration. |
| S09 | A01 supported owned, A02 leased, A03 unverified. |
| S10 | Fictional rainy-season dip and a ฿10,000 refinancing request linked to a declared business loan with ฿2,500 monthly repayments. Confirm terms after integration. |

Use `river_inputs(fixtures, "clean")`, `"ordinary_transfer"` or `"mixed"` for paired checks. Each call returns the relevant inflows and evidence. The tests on this branch verify fixture inputs. Run the downstream scoring and decision checks when those modules land.

## Diya’s pitch segment

Adi opens the clean and mixed River Tea Shop examples on Slide 4, then finishes on the merchant report. Once the shared app confirms score parity, use this wording.

“Both statements capture the same sales for River Tea Shop. The ordinary personal transfer stays out of recorded sales. Another transfer was entered as a sale, but the source record shows it was personal, so a lender reviewer would check that conflict. The same sales evidence gives both versions the same score. Here’s the merchant report the shop can take to a lender.”

## Codex evidence

Codex built the seeded generator and a paired River fixture that preserves every genuine sale ID across three variants. Six local regression tests passed, including the check that the mixed and clean inputs contain identical genuine sales. Re-run the tests with the command above.


## Independent verification

Run `python3 -m unittest discover -s tests -p 'test_diya*.py'` from the repository root. Sixteen tests passed using the fixture generator, the classifier from main, and the review, seasonality, obligations and policy modules from Rishabh’s workstream. Four shared-pipeline tests were skipped while the pipeline was pending.

- River’s three statements produce identical accepted sales. Only the contradicted claim triggers referral.
- Mali’s buyer concentration and surge trigger review. Pim’s fixed prices and Kanya’s expected seasonal dip clear review.
- Policy checks use a fixed demo score. They confirm Somchai’s worked ฿1,066.19 monthly payment, ฿600 expected loss on that example, zero offer exposure from River, the existing-loan deduction for Lek and the release of Kanya’s old repayment when refinancing.
- River’s accepted sales, features, score, demo risk estimate and reasons matched across all three variants against Yash’s transparent scorecard. Four shared-pipeline checks remain. Replace worked pitch figures with the shared app’s actual output before presenting.

### Provisional pitch figures from the team modules

With seed 42 and as of 31 October 2026, a local assembly of the classifier on main, Yash’s scorecard and Rishabh’s policy produced Somchai’s score of 747 (Band B) and a ฿12,000 illustrative offer at ฿1,083.10/month. River scored 734 (Band B) and went to manual review with zero offered exposure. Check those values on the shared app before updating slides. The ฿1,066.19 figure is the worked Band A example.

### Utility and collateral checks

Two more tests passed against Rishabh’s branch. Six synthetic electricity bills name MEA and match Dao’s shop. The MWA water bill was rejected because its account belongs to the landlord. In S09, the freezer is the only asset with supported shop ownership and still needs a lien check. The oven is leased and the mixer lacks ownership evidence. The fixture now includes synthetic purchase prices and ages to support valuation.

### Mixed-account fixture

`load_mixed_account_fixture()` returns the roster, coverage, account transactions and declarations for fictional S11, a snack stall using personal QR only. It has no merchant-settlement rows. Pass `account_transactions` and `declared_counterparties` to `classify_mixed_account`. The default covers customer sales, supplier costs, family transfers, own-account transfers and loan proceeds. `include_employer_controls=True` adds separate classifier-test examples for a verified employer and a declared employer with returned funds. Keep these controls outside business scoring. All three fixture checks passed against Rishabh’s mixed-account classifier. The combined local run completed with 21 passes and four pending shared-pipeline checks.
