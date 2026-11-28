"""Separate business from personal money on a mixed personal PromptPay account.

Owner: Rishabh. Most informal workers have one personal account. Customers,
employers, family, friends and suppliers all use it. A single transfer rarely
says what it is, but the **relationship** with each counterparty does, so this
module classifies counterparties first and then labels their transactions.

Money in
- customer      Many one-off or occasional payers sending small amounts -> business_sale
- employer      Declared employer, regular pay pattern, no money sent back -> wage_income
                (counted only once the employer is verified; declared-only wages are
                shown but kept out of income, so friends cannot pose as employers)
- own_account   The person moving their own money -> excluded, neutral
- lender        Loan disbursement -> excluded (it is debt, not income)
- family/friend Declared family, or a repeat payer who is not a customer or a
                verified employer -> personal, excluded

Money out
- supplier / staff (declared, or a merchant/biller with a stock memo) -> business_expense
- own_account -> excluded, neutral
- everything else -> personal_spending

Gaming checks (refer to a reviewer, never change the score by themselves)
- round_trip: money from a counterparty is mostly sent back to them
- new_regular_payer: a large regular payer that only appeared in the last 60 days
- declared_role_mismatch: declared employer whose payments look nothing like wages

Counterparties are pseudonymous refs (hashed by the data source). No names.
Thresholds are demo settings.
"""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from .ingest import IngestError

TX_COLUMNS = ("tx_id", "vendor_id", "date", "direction", "amount", "counterparty_ref",
              "counterparty_kind", "memo")
EXPLICIT_TRANSFER_KINDS = {"own_account", "lender"}
COUNTERPARTY_KINDS = {"personal", "merchant", "biller", "lender", "own_account"}
DECLARED_ROLES = {"customer", "employer", "supplier", "staff", "family", "own_account", "lender"}

CUSTOMER_MAX_PAYMENTS = 4        # a payer seen more often than this is not a casual customer
CUSTOMER_MAX_THB = 1000          # a single customer payment above this is not a snack or a meal
WAGE_MIN_PAYMENTS = 3
WAGE_MAX_GAP_STD_DAYS = 3.0      # paydays land within a few days of the usual cycle
WAGE_MAX_AMOUNT_CV = 0.25        # pay varies a little (overtime, days worked), not wildly
ROUND_TRIP_SHARE = 0.50          # at least half the money goes back to the same counterparty
NEW_PAYER_DAYS = 60
NEW_PAYER_INCOME_SHARE = 0.30    # and it is at least 30% of all inflows

WAGE_WORDS = ("ค่าแรง", "เงินเดือน", "ค่าจ้าง", "salary", "wage", "pay")
FAMILY_WORDS = ("ให้", "แม่", "พ่อ", "ลูก", "คืน", "ยืม", "gift", "mum", "dad", "loan back",
                "family", "personal transfer", "friend transfer")
STOCK_WORDS = ("ค่าของ", "วัตถุดิบ", "ตลาด", "stock", "supplies", "ingredients", "makro")

LEDGER_COLUMNS = ["tx_id", "vendor_id", "date", "amount", "source_type"]
AUDIT_COLUMNS = ["tx_id", "vendor_id", "date", "direction", "amount", "counterparty_ref",
                 "counterparty_role", "classification", "reason"]
COUNTERPARTY_COLUMNS = ["vendor_id", "counterparty_ref", "counterparty_role", "declared_role",
                        "verified", "inflow_count", "inflow_thb", "outflow_thb", "median_gap_days",
                        "gap_std_days", "amount_cv", "first_seen", "last_seen", "label",
                        "needs_confirmation", "flags", "reason"]


def _frame(table, columns) -> pd.DataFrame:
    frame = table.copy() if isinstance(table, pd.DataFrame) else pd.DataFrame(list(table or []))
    if frame.empty:
        return pd.DataFrame(columns=list(columns))
    missing = [c for c in columns if c not in frame.columns]
    if missing:
        raise IngestError(f"account transactions are missing columns: {', '.join(missing)}")
    return frame


def _has(memos, words) -> bool:
    text = " ".join(str(m).lower() for m in memos if isinstance(m, str))
    return any(word.lower() in text for word in words)


def _prepare(transactions) -> pd.DataFrame:
    frame = _frame(transactions, TX_COLUMNS)
    if frame.empty:
        return frame
    if frame["tx_id"].duplicated().any():
        raise IngestError("account transactions have duplicate tx_id values")
    if not set(frame["direction"]).issubset({"in", "out"}):
        raise IngestError("direction must be 'in' or 'out'")
    unknown = set(frame["counterparty_kind"]) - COUNTERPARTY_KINDS
    if unknown:
        raise IngestError(f"unknown counterparty_kind values: {sorted(unknown)}")
    amounts = pd.to_numeric(frame["amount"], errors="coerce")
    if amounts.isna().any() or (amounts <= 0).any():
        raise IngestError("account transactions need positive amounts")
    frame["amount"] = amounts
    frame["date"] = pd.to_datetime(frame["date"], format="%Y-%m-%d").dt.strftime("%Y-%m-%d")
    return frame


def _declarations(declared) -> dict:
    frame = _frame(declared, ("vendor_id", "counterparty_ref", "declared_role"))
    if frame.empty:
        return {}
    bad = set(frame["declared_role"]) - DECLARED_ROLES
    if bad:
        raise IngestError(f"unknown declared_role values: {sorted(bad)}")
    verified = frame.get("verification_status", pd.Series(["declared"] * len(frame)))
    return {(row.vendor_id, row.counterparty_ref): (row.declared_role, status == "verified")
            for row, status in zip(frame.itertuples(index=False), verified)}


def _pattern(inflows: pd.DataFrame) -> dict:
    days = pd.to_datetime(inflows["date"]).sort_values()
    gaps = days.diff().dt.days.dropna().to_numpy()
    amounts = inflows["amount"].to_numpy()
    return dict(
        inflow_count=len(inflows),
        inflow_thb=float(amounts.sum()),
        median_gap_days=float(np.median(gaps)) if len(gaps) else None,
        gap_std_days=float(np.std(gaps)) if len(gaps) >= 2 else None,
        amount_cv=float(np.std(amounts) / np.mean(amounts)) if len(amounts) >= 2 else None,
        max_amount=float(amounts.max()) if len(amounts) else 0.0,
        first_seen=days.iloc[0].strftime("%Y-%m-%d") if len(days) else None,
        last_seen=days.iloc[-1].strftime("%Y-%m-%d") if len(days) else None,
    )


def _wage_like(p: dict) -> bool:
    return (p["inflow_count"] >= WAGE_MIN_PAYMENTS
            and p["gap_std_days"] is not None and p["gap_std_days"] <= WAGE_MAX_GAP_STD_DAYS
            and p["amount_cv"] is not None and p["amount_cv"] <= WAGE_MAX_AMOUNT_CV)


def _role(kind, declared, verified, p, memos, outflow_thb, as_of, total_inflow) -> tuple[str, list, str]:
    """Return (role, flags, reason) for one counterparty."""
    flags = []
    inflow_thb = p["inflow_thb"]
    if inflow_thb and outflow_thb >= ROUND_TRIP_SHARE * inflow_thb and declared not in ("own_account", "lender"):
        flags.append("round_trip")
    if (p["first_seen"] and p["inflow_count"] >= 2
            and date.fromisoformat(p["first_seen"]) > as_of - timedelta(days=NEW_PAYER_DAYS)
            and total_inflow and inflow_thb >= NEW_PAYER_INCOME_SHARE * total_inflow):
        flags.append("new_regular_payer")

    if kind == "own_account" or declared == "own_account":
        return "own_account", flags, "Transfer between the person's own accounts"
    if kind == "lender" or declared == "lender":
        return "lender", flags, "Loan money, not income"

    if declared == "employer":
        if not _wage_like(p) or "round_trip" in flags:
            flags.append("declared_role_mismatch")
            return "unresolved", flags, "Declared employer, but the payments do not follow a regular pay pattern"
        if not verified:
            return "employer_unverified", flags, "Regular pay from a declared employer, waiting for employer confirmation"
        return "employer", flags, "Regular pay from a verified employer"
    if declared == "family":
        return "family", flags, "Declared family or friend"
    if declared == "supplier":
        return "supplier", flags, "Declared supplier"
    if declared == "staff":
        return "staff", flags, "Declared staff member"

    if p["inflow_count"] and _has(memos, FAMILY_WORDS):
        return "family", flags, "Marked as a family or personal payment"
    if kind in ("merchant", "biller") and p["inflow_count"] == 0:
        return ("supplier" if _has(memos, STOCK_WORDS) else "shop"), flags, "Payments to a business"
    if p["inflow_count"] and _has(memos, ("salary", "wage", "payroll", "contract shift", "เงินเดือน", "ค่าจ้าง", "ค่าแรง")):
        return "unresolved", flags, "Marked as wages, without a verified employer declaration"
    if "round_trip" in flags:
        return "unresolved", flags, "Money was received and sent back to the same payer"
    if 0 < p["inflow_count"] <= CUSTOMER_MAX_PAYMENTS and p["max_amount"] <= CUSTOMER_MAX_THB \
            and "round_trip" not in flags and not _has(memos, FAMILY_WORDS):
        return "customer", flags, "Occasional small payments, like a customer"
    if p["inflow_count"] == 0:
        return "payee", flags, "Money sent out only"
    if _wage_like(p) or _has(memos, WAGE_WORDS):
        return "unresolved", flags, "Regular payer that looks like wages. Declare the employer to count it"
    return "family", flags, "Repeat or large personal payments, not customer sales"


INFLOW_CLASS = {
    "customer": ("business_sale", True), "employer": ("wage_income", True),
    "employer_unverified": ("wage_income_unverified", False), "own_account": ("own_transfer", False),
    "lender": ("loan_received", False), "family": ("personal_transfer", False),
    "unresolved": ("unresolved", False), "supplier": ("unresolved", False), "staff": ("unresolved", False),
    "shop": ("unresolved", False), "payee": ("unresolved", False),
}
INCOME_SEEKING_ROLES = {"customer", "employer", "employer_unverified", "unresolved"}
OUTFLOW_CLASS = {
    "supplier": "business_expense", "staff": "business_expense", "own_account": "own_transfer",
    "lender": "loan_repayment",
}


def classify_mixed_account(transactions, declared_counterparties=None, as_of="2026-10-31"):
    """Return (income_ledger, expense_ledger, audit, counterparties, flags).

    income_ledger   tx_id, vendor_id, date, amount, source_type in {business_sale, wage_income}.
                    Same shape as classify.accepted_sales, so Yash can concatenate them.
    expense_ledger  business expenses only (supplier purchases, staff wages paid).
    audit           every transaction with its role, classification and reason.
    counterparties  one pseudonymous row per (vendor, counterparty) with the pattern measures.
    flags           vendor_id, flag, counterparty_ref, detail: gaming checks for review.py.
    """
    as_of_day = date.fromisoformat(str(as_of)[:10])
    tx = _prepare(transactions)
    declared = _declarations(declared_counterparties)
    empty = (pd.DataFrame(columns=LEDGER_COLUMNS), pd.DataFrame(columns=LEDGER_COLUMNS),
             pd.DataFrame(columns=AUDIT_COLUMNS), pd.DataFrame(columns=COUNTERPARTY_COLUMNS),
             pd.DataFrame(columns=["vendor_id", "flag", "counterparty_ref", "detail"]))
    if tx.empty:
        return empty

    total_in = tx[tx["direction"] == "in"].groupby("vendor_id")["amount"].sum().to_dict()
    roles, cp_rows, flag_rows = {}, [], []
    for (vendor_id, ref), rows in tx.groupby(["vendor_id", "counterparty_ref"]):
        # A person may buy from the shop and separately lend it money. Use ordinary
        # transfers for the payer pattern; loan and own-account rows retain their type.
        kinds = set(rows["counterparty_kind"])
        if kinds & EXPLICIT_TRANSFER_KINDS and kinds - EXPLICIT_TRANSFER_KINDS:
            rows = rows[~rows["counterparty_kind"].isin(EXPLICIT_TRANSFER_KINDS)]
        inflows = rows[rows["direction"] == "in"]
        outflow_thb = float(rows.loc[rows["direction"] == "out", "amount"].sum())
        role_declared, verified = declared.get((vendor_id, ref), (None, False))
        kind = rows["counterparty_kind"].iloc[0]
        p = _pattern(inflows)
        role, flags, reason = _role(kind, role_declared, verified, p, rows["memo"].tolist(),
                                    outflow_thb, as_of_day, total_in.get(vendor_id, 0.0))
        if role not in INCOME_SEEKING_ROLES:
            flags = []  # money that is excluded anyway cannot inflate income, so it is not gaming
        roles[(vendor_id, ref)] = role
        memos = [m for m in inflows["memo"] if isinstance(m, str) and m.strip()]
        label = max(set(memos), key=memos.count) if memos else "Regular payer"
        needs_confirmation = (role == "employer_unverified" or (
            role == "unresolved" and _wage_like(p) and not {"round_trip", "declared_role_mismatch"} & set(flags)))
        cp_rows.append(dict(vendor_id=vendor_id, counterparty_ref=ref, counterparty_role=role,
                            declared_role=role_declared, verified=verified, outflow_thb=outflow_thb,
                            label=label, needs_confirmation=needs_confirmation, flags=flags, reason=reason,
                            **{k: p[k] for k in ("inflow_count", "inflow_thb", "median_gap_days",
                                                 "gap_std_days", "amount_cv", "first_seen", "last_seen")}))
        details = {
            "round_trip": f"฿{outflow_thb:,.0f} of ฿{p['inflow_thb']:,.0f} received was sent back to the same account",
            "new_regular_payer": f"A payer first seen on {p['first_seen']} provides ฿{p['inflow_thb']:,.0f}, "
                                 f"{p['inflow_thb'] / max(total_in.get(vendor_id, 1), 1):.0%} of all money in",
            "declared_role_mismatch": "Declared employer, but payment timing or amounts do not look like pay",
        }
        flag_rows += [dict(vendor_id=vendor_id, flag=f, counterparty_ref=ref, detail=details[f]) for f in flags]

    reason_for = {(c["vendor_id"], c["counterparty_ref"]): c["reason"] for c in cp_rows}
    labels, reasons, counted, row_roles = [], [], [], []
    for row in tx.itertuples(index=False):
        key = (row.vendor_id, row.counterparty_ref)
        role, reason = roles[key], reason_for[key]
        if row.counterparty_kind == "own_account":
            role, reason = "own_account", "Transfer between the person's own accounts"
        elif row.counterparty_kind == "lender":
            role, reason = "lender", "The statement identifies a loan transaction"
        row_roles.append(role)
        if row.direction == "in":
            label, counts = INFLOW_CLASS[role]
        else:
            label = OUTFLOW_CLASS.get(role)
            if label is None:
                label = "business_expense" if role in ("supplier",) else "personal_spending"
            counts = label == "business_expense"
        labels.append(label)
        counted.append(counts)
        reasons.append(reason)
    tx["counterparty_role"] = row_roles
    tx["classification"] = labels
    tx["reason"] = reasons

    audit = tx.reindex(columns=AUDIT_COLUMNS).sort_values(["vendor_id", "date", "tx_id"]).reset_index(drop=True)
    income = tx[(tx["direction"] == "in") & pd.Series(counted, index=tx.index)]
    income = income.assign(source_type=income["classification"])[LEDGER_COLUMNS]
    expenses = tx[(tx["direction"] == "out") & (tx["classification"] == "business_expense")]
    expenses = expenses.assign(source_type=expenses["counterparty_role"].map(
        {"supplier": "supplier_purchase", "staff": "staff_wages"}))[LEDGER_COLUMNS]
    return (income.sort_values(["vendor_id", "date", "tx_id"]).reset_index(drop=True),
            expenses.sort_values(["vendor_id", "date", "tx_id"]).reset_index(drop=True),
            audit,
            pd.DataFrame(cp_rows, columns=COUNTERPARTY_COLUMNS),
            pd.DataFrame(flag_rows, columns=["vendor_id", "flag", "counterparty_ref", "detail"]))


CONFIRM_COLUMNS = ["vendor_id", "counterparty_ref", "label", "payments", "monthly_amount_thb",
                   "first_seen", "last_seen", "declared", "reason"]


def payers_to_confirm(counterparties) -> list[dict]:
    """Regular payers that look like wages but don't count yet, for the "Who pays you?" card.

    Pass the 4th output of classify_mixed_account. Each item is one question to
    ask the vendor: "<label>, about ฿<monthly_amount_thb> a month since
    <first_seen>. Is this your employer?" `declared` is True when the vendor has
    already said "employer" and only proof is missing. Payers caught sending
    money back, or declared employers that don't pay like one, are never offered
    here: they go to review instead.

    Answer with a declaration dict and re-run classify_mixed_account:
        {vendor_id, counterparty_ref, declared_role: "employer" | "family",
         verification_status: "verified" | "declared", evidence_ref}
    Only "verified" employers count as wage_income.
    """
    frame = counterparties if isinstance(counterparties, pd.DataFrame) else pd.DataFrame(list(counterparties or []))
    if frame.empty or "needs_confirmation" not in frame:
        return []
    items = []
    for row in frame[frame["needs_confirmation"].astype(bool)].to_dict(orient="records"):
        first, last = pd.Timestamp(row["first_seen"]), pd.Timestamp(row["last_seen"])
        cycle = row["median_gap_days"] if row["median_gap_days"] and not pd.isna(row["median_gap_days"]) else 30.44
        months = max(1.0, ((last - first).days + cycle) / 30.44)  # n payments cover n pay periods
        items.append(dict(
            vendor_id=row["vendor_id"], counterparty_ref=row["counterparty_ref"], label=row["label"],
            payments=int(row["inflow_count"]), monthly_amount_thb=round(row["inflow_thb"] / months, -1),
            first_seen=row["first_seen"], last_seen=row["last_seen"],
            declared=row["counterparty_role"] == "employer_unverified",
            reason=("Declared as your employer. Upload proof, such as an employer letter, so it counts"
                    if row["counterparty_role"] == "employer_unverified"
                    else "Regular payments that look like pay. Tell us who this is so it can count"),
        ))
    return sorted(items, key=lambda item: (item["vendor_id"], -item["monthly_amount_thb"]))
