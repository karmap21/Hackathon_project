# Live demo upload packs

All names, transactions, balances, issuers and payments are fictional. Each profile uses one personal account for business and personal activity. Amounts are in THB. November statements end on the 25th, the common demo cut-off.

| Profile | Statement coverage | Income pattern | November bills |
|---|---|---|---|
| DEMO01 · Mali S. | 9 statement months, March to November 2026 | Food-stall receipts and regular part-time salary | Phone, electricity and rent all paid in full before their due dates |
| DEMO02 · Niran K. | 12 statement months, December 2025 to November 2026 | Repair receipts and variable contract-shift pay | All paid in full after their due dates. Every bill shows both dates |
| DEMO03 · Pim T. | 3 statement months, September to November 2026 | Sewing receipts, family transfers and one loan disbursement | All unpaid as of 25 November. Each bill shows the full outstanding balance |

Each folder has a personal account statement PDF, three individual bill PDFs and two CSVs with the same underlying rows. Use the PDFs for the upload flow and the CSVs for structured demo loading if needed. The transaction CSV includes classified-source hints such as pseudonymous counterparty references and a running balance. Salary and contract-shift transactions are present as synthetic test inputs. The app's scoring rules determine what counts. The phone bill is included as a demo upload and may require explicit support in the app's bill type list.

## Collateral evidence

Each demo includes `collateral-ownership.pdf` for the Evidence screen plus `asset-claims.csv` and `asset-evidence.csv` for structured assessment. The CSVs join using vendor ID, asset ID and evidence filename.

| Applicant | Asset | Illustrative details |
|---|---|---|
| Mali S. | 5-year-old Toyota Yaris | 2021 registration, 62,500 km, original price THB 589,000 |
| Niran K. | Two-bedroom single-storey house | 82 sq m interior on 42 sq wah in Nakhon Pathom, built in 2017 |
| Pim T. | 6-year-old Honda Scoopy i scooter | 2020 registration, 28,600 km, original price THB 48,500 |

All records are fictional. Prices are sample original prices rather than appraisals. The collateral module recognizes the three ownership records and marks all three as pending a lien check. The current website groups both vehicle uploads under the motorbike evidence type. It routes the house title deed to the land evidence type and leaves it in checking. The structured claims preserve the actual asset types car, house and motorbike.
