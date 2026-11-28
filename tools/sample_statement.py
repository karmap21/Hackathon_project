"""Make a fictional sample bank statement PDF for the demo and the tests.

Owner: Rishabh. The statement is built from Diya's mixed-account fixture (S11,
a snack stall paid by personal PromptPay), so reading the PDF back must give
the same classification as the fixture itself. Every page says SAMPLE. The
issuer is a made-up "Sample Bank"; no real bank's name or branding is used.

    python -m tools.sample_statement            # writes data/samples/SAMPLE_statement_S11.pdf
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from fpdf import FPDF

from src.data import load_mixed_account_fixture

OUT = Path(__file__).resolve().parent.parent / "data" / "samples" / "SAMPLE_statement_S11.pdf"
OPENING_BALANCE = 20000.00
FIRST_NAMES = ["NARI", "SOMSAK", "PIM", "ANAN", "MALEE", "KITTI", "DARA", "WIT", "NOK", "CHAI", "PORN", "TAN"]

# (counterparty_kind, direction) -> statement transaction type
TX_TYPE = {
    ("personal", "in"): "PromptPay In",
    ("personal", "out"): "PromptPay Out",
    ("merchant", "in"): "Business Transfer In",
    ("merchant", "out"): "QR Payment",
    ("biller", "out"): "Bill Payment",
    ("own_account", "in"): "Own Account Transfer In",
    ("own_account", "out"): "Own Account Transfer Out",
    ("lender", "in"): "Loan Disbursement",
    ("lender", "out"): "Loan Repayment",
}


def masked_party(ref: str, kind: str) -> str:
    """A fictional masked name and account, the way statements print them."""
    digest = int(hashlib.sha256(ref.encode()).hexdigest(), 16)
    account = f"x{digest % 10000:04d}"
    if kind == "own_account":
        return f"OWN SAVINGS {account}"
    if kind == "lender":
        return f"SAMPLE LOAN SERVICE {account}"
    if kind == "biller":
        return f"MEA BILL {account}"
    name = FIRST_NAMES[digest % len(FIRST_NAMES)]
    surname = chr(ord("A") + (digest // 7) % 26)
    shop = " SHOP" if kind == "merchant" else ""
    return f"{'MR' if digest % 2 else 'MS'} {name} {surname}***{shop} {account}-{digest % 997:03d}"


def be_date(iso: str) -> str:
    year, month, day = iso.split("-")
    return f"{day}/{month}/{int(year) + 543}"


def statement_lines(fixture, tamper_row: int | None = None) -> tuple[list[str], dict]:
    rows = sorted(fixture.account_transactions, key=lambda r: (r["date"], r["tx_id"]))
    balance = OPENING_BALANCE
    lines = []
    for index, row in enumerate(rows):
        signed = row["amount"] if row["direction"] == "in" else -row["amount"]
        balance += signed
        shown_amount = signed + (500 if index == tamper_row else 0)  # an edited amount, balance left alone
        minute = index % 600
        prep = "From" if row["direction"] == "in" else "To"
        memo = f" | Note: {row['memo']}" if row.get("memo") else ""
        lines.append(
            f"{be_date(row['date'])} {8 + minute // 60:02d}:{minute % 60:02d} | "
            f"{TX_TYPE[(row['counterparty_kind'], row['direction'])]} | "
            f"{prep}: {masked_party(row['counterparty_ref'], row['counterparty_kind'])} | "
            f"{shown_amount:+,.2f} | Bal {balance:,.2f}{memo}")
    meta = dict(start=be_date(fixture.coverage[0]["coverage_start"]),
                end=be_date(fixture.coverage[0]["coverage_end"]), closing=balance)
    return lines, meta


def build_statement_pdf(fixture=None, tamper_row: int | None = None) -> bytes:
    fixture = fixture or load_mixed_account_fixture(include_employer_controls=True)
    lines, meta = statement_lines(fixture, tamper_row)
    pdf = FPDF(orientation="L", format="A4")
    pdf.set_auto_page_break(True, margin=12)
    pdf.set_font("Helvetica", size=7)

    def header():
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(0, 5, "SAMPLE - FICTIONAL STATEMENT FOR A HACKATHON DEMO. NOT A REAL BANK DOCUMENT.",
                 new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", size=7)

    pdf.add_page()
    header()
    for text in (
        "Issuer: Sample Bank (fictional)",
        "Savings account e-statement",
        "Account holder: Canal Snack Stall (SAMPLE)",
        "Account: xxx-x-x0011",
        f"Statement period: {meta['start']} - {meta['end']}",
        f"Opening balance THB {OPENING_BALANCE:,.2f}",
        "Date | Time | Type | Counterparty | Amount THB | Balance | Note",
    ):
        pdf.cell(0, 4, text, new_x="LMARGIN", new_y="NEXT")
    for line in lines:
        if pdf.get_y() > 190:
            pdf.add_page()
            header()
        pdf.cell(0, 3.6, line, new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 4, f"Closing balance THB {meta['closing']:,.2f}", new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(build_statement_pdf())
    print(f"Wrote {OUT}")
