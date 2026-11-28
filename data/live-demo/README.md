# Live demo upload packs

All names, transactions, balances, issuers and payments are fictional. Each profile uses one personal account for business and personal activity. Amounts are in THB. November statements end on the 25th, the common demo cut-off.

| Profile | Statement coverage | Income pattern | November bills |
|---|---|---|---|
| DEMO01 · Mali S. | 9 statement months, March to November 2026 | Food-stall receipts and regular part-time salary | Phone, electricity and rent all paid in full before their due dates |
| DEMO02 · Niran K. | 12 statement months, December 2025 to November 2026 | Repair receipts and variable contract-shift pay | All paid in full after their due dates. Every bill shows both dates |
| DEMO03 · Pim T. | 3 statement months, September to November 2026 | Sewing receipts, family transfers and one loan disbursement | All unpaid as of 25 November. Each bill shows the full outstanding balance |

Each folder has a personal account statement PDF, three individual bill PDFs and two CSVs with the same underlying rows. Use the PDFs for the upload flow and the CSVs for structured demo loading if needed. The transaction CSV includes classified-source hints such as pseudonymous counterparty references and a running balance. Salary and contract-shift transactions are present as synthetic test inputs. The app's scoring rules determine what counts. The phone bill is included as a demo upload and may require explicit support in the app's bill type list.
