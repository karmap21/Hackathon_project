# Soi Score

Soi Score turns a fictional Thai merchant’s mixed bank statement and business bills into a cash-flow report the merchant can download. The demo opens with Diya’s sample PDFs already loaded.

**[Open the live Soi Score demo](https://greatest-craft-uploaded-adjustments.trycloudflare.com/)** on your phone or laptop. Start with Mali, open **Evidence** to see which payments count, then open **Report** to download her sample PDF.

## Run locally

Use Python 3.12. From the repository root, run the following in PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open [the local application](http://localhost:8501). Restart Streamlit after pulling code changes. To run the tests, use `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`.

## Presenter walkthrough

For a phone demo on Windows, start the app on port 8501, then run `Start phone demo.cmd` and open the printed Cloudflare URL. Keep the laptop awake and both processes running.

1. Select **Mali S.** on Home. Open **Evidence** to see which receipts and bills count. Add a bill from Niran’s folder to demonstrate the account-holder check.
2. Switch to **Niran K.** and compare the payment dates and score. Switch to **Pim T.** to show what happens with 86 days of records. Yash’s calculator requires 90 days to issue a score.
3. Open **Report**, download the PDF, and choose a bank to open its website. The merchant controls where to send the report. The demo does not transmit files to banks.

## How the score is produced

The dated sample packs live in `data/live-demo/demo01`, `demo02`, and `demo03`. The common assessment date is 25 November 2026.

Adi’s evidence checks read the PDF and match its holder. Rishabh’s reader reconciles statements, classifies individual transactions, checks bills and records items for review. Yash’s calculator receives eligible business sales, verified employee wages, statement coverage and verified business bills. Personal transfers, wages and loan proceeds are excluded from business sales. Collateral estimates appear separately when a merchant supplies asset evidence. The screen and downloadable report use the same assessment.

All three profiles are fictional. The 300–850 score is a hackathon demonstration of cash-flow reliability. A bank makes its own lending decision.
