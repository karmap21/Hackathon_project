"""The shop's business bills and existing business loans.

Owner: Rishabh.

**Bills: collection and verification only.** Rishabh checks that each bill
was paid to a government utility of the right kind, and that the account is in
the shop's name. Verified bills, with their due and paid dates, go to Yash,
whose scoring system judges how regularly they were paid. This module does not
judge timeliness.

| Bill type   | Accepted payee                                                   |
|-------------|------------------------------------------------------------------|
| electricity | MEA or PEA (การไฟฟ้านครหลวง, การไฟฟ้าส่วนภูมิภาค, or just การไฟฟ้า) |
| water       | MWA or PWA (การประปานครหลวง, การประปาส่วนภูมิภาค, or just การประปา) |
| phone       | A licensed mobile operator (AIS, True, dtac, NT)                 |
| stall_rent  | Not a utility: payee recorded, no government check               |

Live-demo simplification (28 Nov): the area check (MEA vs PEA by province)
and duplicate-bill removal are switched off. A pilot would turn both back on.

Bills are not deducted from the budget again, because the stated budget is
already after operating costs.

**Existing business loans** are subtracted from the repayment budget in
policy.py. Declared loans count the same as verified ones, because leaving out
a debt someone told us about would be reckless. Business borrowing only, never
personal or household debt.
"""
from __future__ import annotations

import math
import re

import pandas as pd

from .ingest import IngestError

METRO_PROVINCES = {"Bangkok", "Nonthaburi", "Samut Prakan"}
BANGKOK_DISTRICTS = {
    "Bang Rak", "Phra Nakhon", "Pathum Wan", "Dusit", "Chatuchak", "Din Daeng", "Khlong San",
    "Huai Khwang", "Bang Kapi", "Lat Phrao", "Sathon", "Bang Na", "Yan Nawa", "Ratchathewi",
    "Phaya Thai", "Bang Sue", "Thon Buri", "Bangkok Noi", "Khlong Toei", "Watthana",
}
UTILITIES = {  # code: (exact code, longer names that identify it on their own)
    "MEA": ("mea", "การไฟฟ้านครหลวง", "metropolitan electricity"),
    "PEA": ("pea", "การไฟฟ้าส่วนภูมิภาค", "provincial electricity"),
    "MWA": ("mwa", "การประปานครหลวง", "metropolitan waterworks"),
    "PWA": ("pwa", "การประปาส่วนภูมิภาค", "provincial waterworks"),
}
GENERIC_ISSUERS = {  # bill type -> names that identify the right kind of utility without the area
    "electricity": {"การไฟฟ้า", "electricity authority"},
    "water": {"การประปา", "waterworks authority"},
}
EXPECTED_UTILITY = {  # bill type -> (metro utility, provincial utility)
    "electricity": ("MEA", "PEA"),
    "water": ("MWA", "PWA"),
}
PHONE_OPERATORS = ("ais", "true", "dtac", "nt", "advanced info service", "national telecom")

OBLIGATION_COLUMNS = [
    "vendor_id", "bills_supplied", "bills_verified", "bills_rejected", "bills_period",
    "existing_repayments_thb", "outstanding_business_debt_thb", "informal_debt_thb",
    "liabilities", "obligation_notes",
]
VERIFIED_BILL_COLUMNS = [
    "bill_id", "vendor_id", "bill_type", "period", "due_date", "paid_date", "amount_thb",
    "payee", "payee_utility", "payee_check", "account_matches_shop", "verified", "check_reason",
]


def _records(table) -> pd.DataFrame:
    return table.copy() if isinstance(table, pd.DataFrame) else pd.DataFrame(list(table or []))


def _blank(value) -> bool:
    return value is None or (isinstance(value, float) and pd.isna(value)) or str(value).strip() == ""


def confirmed(value) -> bool:
    """Accept an explicit affirmative verification flag, including CSV text."""
    return str(value).strip().casefold() in {"true", "1"}


def region_of(district=None, province=None) -> str:
    """'metro', 'provincial' or 'unknown' from the shop's province or Bangkok district."""
    if not _blank(province):
        return "metro" if str(province).strip() in METRO_PROVINCES else "provincial"
    if not _blank(district) and str(district).strip() in BANGKOK_DISTRICTS:
        return "metro"
    return "unknown"


def utility_of(payee) -> str | None:
    """Map a payee name or code to MEA, PEA, MWA or PWA, or None."""
    if _blank(payee):
        return None
    text = str(payee).strip().lower()
    for code, names in UTILITIES.items():
        if text == names[0] or any(name in text for name in names[1:]):
            return code
    return None


def _check_payee(bill_type, payee, region) -> tuple[str, str | None, str]:
    """Return (payee_check, utility_code, reason). Check is pass, fail, missing or not_applicable."""
    expected = EXPECTED_UTILITY.get(bill_type)
    code = utility_of(payee)
    if bill_type == "phone":
        if _blank(payee):
            return "missing", None, "Mobile operator not shown on the bill"
        words = set(re.findall(r"[a-z]+", str(payee).lower()))
        named = any(op in words if " " not in op else op in str(payee).lower() for op in PHONE_OPERATORS)
        return (("pass", None, f"Paid to {payee}, a licensed mobile operator") if named else
                ("fail", None, f"Payee '{payee}' is not a recognised mobile operator"))
    if expected is None:
        return "not_applicable", code, f"{bill_type} is not a government utility bill; payee recorded only"
    if _blank(payee):
        return "missing", None, "Payee not shown on the bill"
    if code in expected:
        return "pass", code, f"Paid to {code}, a government {bill_type} utility"
    if str(payee).strip().lower() in GENERIC_ISSUERS.get(bill_type, set()):
        return "pass", None, f"Paid to {payee}, a government {bill_type} utility"
    return "fail", code, f"Payee '{payee}' is not a government {bill_type} utility"


def verify_bills(bills, roster, *, demo_phone_bill_ids=()) -> pd.DataFrame:
    """One row per bill with payee and account-name checks. Hand the `verified` rows to Yash."""
    frame = _records(bills)
    if frame.empty:
        return pd.DataFrame(columns=VERIFIED_BILL_COLUMNS)
    # Live demo: no duplicate removal. Repeated bill IDs are renamed so nothing crashes.
    if frame["bill_id"].duplicated().any():
        frame = frame.assign(bill_id=[f"{b}#{i}" if dup else b for i, (b, dup) in
                                      enumerate(zip(frame["bill_id"], frame["bill_id"].duplicated()))])
    shops = {row["vendor_id"]: row for row in _records(roster).to_dict(orient="records")}
    rows = []
    for bill in frame.to_dict(orient="records"):
        shop = shops.get(bill["vendor_id"], {})
        region = region_of(shop.get("district"), shop.get("province"))
        payee = bill.get("payee")
        check, code, reason = _check_payee(bill["bill_type"], payee, region)
        if (bill["bill_id"] in demo_phone_bill_ids and bill["bill_type"] == "phone"
                and str(payee).strip().casefold() == "demo mobile service"):
            check, reason = "pass", "Matched the fictional phone operator in the bundled demo evidence"
        matches = confirmed(bill.get("account_matches_shop"))
        amount = pd.to_numeric(bill.get("amount_thb"), errors="coerce")
        has_amount = pd.notna(amount) and math.isfinite(amount) and amount > 0
        if not has_amount:
            reason = "No positive bill amount could be verified. " + reason
        if not matches:
            reason = "Account is not in the shop's name. " + reason
        rows.append(dict(
            bill_id=bill["bill_id"], vendor_id=bill["vendor_id"], bill_type=bill["bill_type"],
            period=bill.get("period"), due_date=bill.get("due_date"),
            paid_date=None if _blank(bill.get("paid_date")) else bill.get("paid_date"),
            amount_thb=float(amount) if has_amount else None, payee=None if _blank(payee) else payee,
            payee_utility=code, payee_check=check, account_matches_shop=matches,
            verified=matches and has_amount and check in ("pass", "not_applicable"), check_reason=reason,
        ))
    return pd.DataFrame(rows, columns=VERIFIED_BILL_COLUMNS)


def _bill_summary(checked: pd.DataFrame) -> dict:
    summary = {}
    for vendor_id, rows in checked.groupby("vendor_id"):
        ok = rows[rows["verified"].astype(bool)]
        periods = sorted(str(p) for p in ok["period"].dropna())
        summary[vendor_id] = dict(
            bills_supplied=len(rows), bills_verified=len(ok), bills_rejected=len(rows) - len(ok),
            bills_period=f"{periods[0]} to {periods[-1]}" if periods else None,
            rejected_reasons=rows.loc[~rows["verified"].astype(bool), "check_reason"].tolist(),
        )
    return summary


def _liability_rows(liabilities) -> dict:
    frame = _records(liabilities)
    if frame.empty:
        return {}
    if frame["liability_id"].duplicated().any():
        raise IngestError("business_liabilities has duplicate liability_id values")
    for column in ("monthly_repayment_thb", "outstanding_thb"):
        values = pd.to_numeric(frame[column], errors="coerce")
        if values.isna().any() or (values < 0).any():
            raise IngestError(f"business_liabilities has missing or negative {column}")
        frame[column] = values
    summary = {}
    for vendor_id, rows in frame.groupby("vendor_id"):
        summary[vendor_id] = dict(
            existing_repayments_thb=round(float(rows["monthly_repayment_thb"].sum()), 2),
            outstanding_business_debt_thb=round(float(rows["outstanding_thb"].sum()), 2),
            informal_debt_thb=round(float(rows.loc[rows["lender_type"] == "informal", "outstanding_thb"].sum()), 2),
            liabilities=[dict(
                liability_id=row.liability_id, lender_type=row.lender_type,
                monthly_repayment_thb=float(row.monthly_repayment_thb),
                outstanding_thb=float(row.outstanding_thb),
                verification_status=row.verification_status,
            ) for row in rows.itertuples(index=False)],
        )
    return summary


def assess_obligations(bills, liabilities, roster, as_of=None, coverage=None) -> pd.DataFrame:
    """One row per rostered shop: bill verification counts and existing business loans.

    The bill-by-bill records for Yash come from `verify_bills(bills, roster)`.
    `as_of` and `coverage` are accepted for the shared signature.
    """
    bill_info = _bill_summary(verify_bills(bills, roster))
    loan_info = _liability_rows(liabilities)
    rows = []
    for vendor_id in _records(roster)["vendor_id"]:
        bill = bill_info.get(vendor_id, {})
        loan = loan_info.get(vendor_id, {})
        notes = []
        if not bill.get("bills_supplied"):
            notes.append("No business bills supplied")
        notes.extend(bill.get("rejected_reasons", []))
        if loan.get("informal_debt_thb"):
            notes.append(f"Declared informal business debt of ฿{loan['informal_debt_thb']:,.0f}")
        rows.append(dict(
            vendor_id=vendor_id,
            bills_supplied=int(bill.get("bills_supplied", 0)),
            bills_verified=int(bill.get("bills_verified", 0)),
            bills_rejected=int(bill.get("bills_rejected", 0)),
            bills_period=bill.get("bills_period"),
            existing_repayments_thb=loan.get("existing_repayments_thb", 0.0),
            outstanding_business_debt_thb=loan.get("outstanding_business_debt_thb", 0.0),
            informal_debt_thb=loan.get("informal_debt_thb", 0.0),
            liabilities=loan.get("liabilities", []),
            obligation_notes=notes,
        ))
    return pd.DataFrame(rows, columns=OBLIGATION_COLUMNS)
