"""PLACEHOLDER sample ledger behind the Report tab. Not real transactions.

Turns the evidence a person has added into the dated payments that evidence
stands for (bills, housing, business sales), deterministically, so the Report
page and the PDF always agree with the rest of the app. Only summaries: no
payer names, account numbers or customer records. Replace with the backend's
verified bills / accepted sales when the pipeline is wired in.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from random import Random

from views.score_stub import CATALOGUE

PERIOD_END = date(2026, 10, 31)  # as-of date used across the team's fixtures


@dataclass
class Row:
    when: date
    what: str
    payee: str
    amount: float
    status: str          # "On time" | "Late" | "Excluded" | "Counted" | "Checking"
    note: str = ""


@dataclass
class Section:
    key: str
    title: str
    thai: str
    blurb: str
    rows: list[Row] = field(default_factory=list)


def _months_back(n: int, end: date = PERIOD_END) -> list[date]:
    out, y, m = [], end.year, end.month
    for _ in range(n):
        out.append(date(y, m, 1))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return list(reversed(out))


def _bills(eid: str, payee: str, label: str, months: int, lo: int, hi: int, late: set[int] = frozenset()) -> list[Row]:
    rng = Random(eid)
    rows = []
    for i, m in enumerate(_months_back(months)):
        due = date(m.year, m.month, 15)
        late_here = i in late
        paid = date(m.year, m.month, 19 if late_here else rng.randint(6, 14))
        rows.append(Row(paid, f"{label} · {m.strftime('%b %Y')}", payee, float(rng.randint(lo, hi)),
                        "Late" if late_here else "On time",
                        f"due {due.day} {due.strftime('%b')}"))
    return rows


def _from_proof(proof, label: str, payee: str) -> list[Row]:
    rows = []
    for p in proof.payments:
        when = p.paid or p.due
        status = "On time" if p.on_time else "Late"
        note = f"due {p.due.day} {p.due.strftime('%b')}" + ("" if p.on_time else
               (f", paid {p.days_late} days late" if p.paid else ", unpaid"))
        rows.append(Row(when, f"{label} · {p.due.strftime('%b %Y')}", proof.issuer or payee,
                        p.amount or 0.0, status, note))
    return rows


def build(evidence: list[str], proofs: list | None = None) -> list[Section]:
    """Uses the real due/paid dates from verified bill proofs where they exist; sample rows otherwise."""
    ev = set(evidence)
    real = {pr.eid: pr for pr in (proofs or []) if pr.status == "verified" and pr.payments and pr.source == "upload"}
    bills = Section("bills", "Bills", "ค่าบิล", "Utility and phone bills paid in your name.")
    housing = Section("housing", "Housing", "ที่อยู่อาศัย", "Rent and mortgage instalments.")
    sales = Section("sales", "Business sales", "ยอดขาย",
                    "PromptPay QR sales by month. Individual customer payments are never listed.")
    left = Section("left", "Left out of your score", "ไม่นับรวมในคะแนน",
                   "Money and documents that were checked but don't count.")
    assets = Section("assets", "Things you own", "ทรัพย์สิน", "Collateral documents on file.")

    if "elec" in ev:
        bills.rows += _from_proof(real["elec"], "Electricity", "MEA") if "elec" in real else _bills("elec", "MEA", "Electricity", 12, 430, 640)
    if "water" in ev:
        bills.rows += _from_proof(real["water"], "Water", "MWA") if "water" in real else _bills("water", "MWA", "Water", 12, 95, 160)
    if "phone" in ev:
        bills.rows += _from_proof(real["phone"], "Phone (postpaid)", "Mobile operator") if "phone" in real else _bills("phone", "Mobile operator", "Phone (postpaid)", 18, 399, 399)
    if "rent" in ev:
        housing.rows += _from_proof(real["rent"], "Rent", "Landlord (shophouse)") if "rent" in real else _bills("rent", "Landlord (shophouse)", "Rent", 24, 6500, 6500, late={9})
    if "mortgage" in ev:
        housing.rows += _from_proof(real["mortgage"], "Mortgage", "Bank (condo loan)") if "mortgage" in real else _bills("mortgage", "Bank (condo loan)", "Mortgage", 36, 8200, 8200)
    if "receipts" in ev:
        rng = Random("receipts")
        months = _months_back(6)
        counts = [29, 31, 30, 31, 30, 31]  # 182 qualified sales across May–Oct
        for m, n in zip(months, counts):
            sales.rows.append(Row(date(m.year, m.month, 28), f"{n} business sales · {m.strftime('%b %Y')}",
                                  "PromptPay QR", float(rng.randint(24800, 27400)), "Counted"))
    if "transfer" in ev:
        left.rows.append(Row(date(2026, 10, 3), "Transfer from a relative", "PromptPay transfer", 5000.0,
                             "Excluded", "Personal transfer, not a business sale"))
    if "water_other" in ev:
        left.rows.append(Row(date(2026, 10, 12), "Water bill · Oct 2026", "MWA", 132.0, "Excluded",
                             "Account is in the landlord's name"))
    for eid, label in (("motorbike", "Motorbike registration book"), ("gold", "Gold savings receipt"),
                       ("land", "Land title deed (Chanote)")):
        if eid in ev:
            status = "Checking" if CATALOGUE[eid][5] == "checking" else "Counted"
            assets.rows.append(Row(PERIOD_END, label, "Document", 0.0, status, CATALOGUE[eid][3]))

    for s in (bills, housing, sales, left):
        s.rows.sort(key=lambda r: r.when)
    return [s for s in (bills, housing, sales, left, assets) if s.rows]


def summary(sections: list[Section]) -> dict:
    by = {s.key: s for s in sections}
    bill_rows = by["bills"].rows if "bills" in by else []
    house_rows = by["housing"].rows if "housing" in by else []
    sale_rows = by["sales"].rows if "sales" in by else []
    all_rows = [r for s in sections for r in s.rows]
    start = min((r.when for r in all_rows), default=PERIOD_END)
    end = max((r.when for r in all_rows), default=PERIOD_END)
    return dict(
        start=start, end=end,
        bills_on_time=sum(r.status == "On time" for r in bill_rows), bills_total=len(bill_rows),
        housing_on_time=sum(r.status == "On time" for r in house_rows), housing_total=len(house_rows),
        sales_total=sum(r.amount for r in sale_rows), sales_months=len(sale_rows),
        payments=len([r for r in all_rows if r.status in ("On time", "Late")]),
    )
