# Synthetic fixture handoff

Run `python3 -m unittest discover -s tests -p test_diya_fixtures.py` from the repository root.

`src.data.load_fixtures(seed=42)` returns named tables as lists of records. Use `pandas.DataFrame(fixtures.raw_inflows)` or the equivalent for each consumer. Use `scenario_ids` to select demo applicants. The roster also includes 500 training shops. Only those shops have fictional subsequent-default labels.

Sale evidence joins on `vendor_id`, `evidence_ref` and `amount`. Evidence types are `merchant_settlement` and `personal_transfer`. Asset evidence joins on `vendor_id`, `asset_id` and `evidence_ref`. Its types are `ownership_document` and `lease_document`. Missing trade concentration and evidence references are null.

The three River CSVs show five synthetic inflows and the three expected accepted rows. They are an abbreviated sample, independent of the full generated run.

| ID | Expected integrated behavior |
|---|---|
| S01 | Illustrative offer. Request is ฿12,000 and the assumed budget is ฿1,500/month. Confirm fitted band and payment before quoting them. |
| S02 | Manual review. Largest business buyer share is 65%, and final 14-day mean is 3× the earlier mean. Offered exposure is zero. |
| S03 | Insufficient history, with 14 covered days. |
| S04 | No offer. Available repayment budget is zero. |
| S05 | Identical ฿50 sales alone cause no review. |
| S06 | Covered Sundays are zero-sales days. |
| S08 | Clean, ordinary-transfer and mixed variants contain the same sales. Only the contradicted sale claim triggers referral. Confirm identical features and scores after integration. |
| S09 | A01 supported owned, A02 leased, A03 unverified. |

Use `river_inputs(fixtures, "clean")`, `"ordinary_transfer"` or `"mixed"` for paired checks. Each call returns the relevant inflows and evidence. The tests on this branch verify fixture inputs. Run the downstream scoring and decision checks when those modules land.

## Diya’s pitch segment

“On this fictional River Tea Shop case, the sales evidence is identical in both statements. An ordinary personal transfer stays out of sales and leaves the review status alone. In the second statement, a transfer was claimed as a sale, but the supporting record identifies it as personal. That conflict sends the application to a reviewer. The cash-flow score stays the same, and the case adds zero to the amount offered.” Use this wording once the integrated output confirms it.

## Codex evidence

Codex built the seeded generator and a paired River fixture that preserves every genuine sale ID across three variants. Six local regression tests passed, including the check that the mixed and clean inputs contain identical genuine sales. Re-run the tests with the command above.
