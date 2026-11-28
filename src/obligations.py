"""The shop's business bills and existing business loans.

Owner: Rishabh.

Bills (electricity, water, stall rent) are **evidence for the lender**: how
many were counted and how many were paid on time. They are not deducted from
the budget again, because the stated budget is already after operating costs.
Only bills whose account matches the shop count. A bill paid on or before its
due date is on time (demo setting, no grace period). An unpaid bill counts as
late once its due date has passed, and is ignored if it is not yet due.

Existing business loans are **subtracted from the repayment budget** in
policy.py. Declared loans count the same as verified ones, because leaving
out a debt someone told us about would be reckless. Business borrowing only,
never personal or household debt.
"""
from __future__ import annotations

from datetime import date

import pandas as pd

from .ingest import IngestError

OBLIGATION_COLUMNS = [
    "vendor_id", "bills_counted", "bills_on_time", "bills_on_time_share", "bills_excluded",
    "bills_period", "monthly_bill_cost_thb", "existing_repayments_thb",
    "outstanding_business_debt_thb", "informal_debt_thb", "liabilities", "obligation_notes",
]


def _records(table) -> pd.DataFrame:
    return table.copy() if isinstance(table, pd.DataFrame) else pd.DataFrame(list(table))


def _blank(value) -> bool:
    return value is None or (isinstance(value, float) and pd.isna(value)) or str(value).strip() == ""


def _bill_rows(bills, as_of: date) -> dict:
    """Per-shop bill summary. Returns {vendor_id: dict}."""
    frame = _records(bills)
    if frame.empty:
        return {}
    if frame["bill_id"].duplicated().any():
        raise IngestError(f"business_bills has duplicate bill_id values: {frame.loc[frame['bill_id'].duplicated(), 'bill_id'].head(3).tolist()}")
    summary = {}
    for vendor_id, rows in frame.groupby("vendor_id"):
        matches = rows["account_matches_shop"].astype(bool)
        counted, excluded = rows[matches], rows[~matches]
        on_time = late = 0
        periods = []
        for bill in counted.itertuples(index=False):
            due = date.fromisoformat(str(bill.due_date)[:10])
            if _blank(bill.paid_date):
                if due < as_of:
                    late += 1
                    periods.append(str(bill.period))
                continue
            paid = date.fromisoformat(str(bill.paid_date)[:10])
            on_time += paid <= due
            late += paid > due
            periods.append(str(bill.period))
        assessed = on_time + late
        months = counted["period"].nunique()
        summary[vendor_id] = dict(
            bills_counted=assessed,
            bills_on_time=on_time,
            bills_on_time_share=(on_time / assessed) if assessed else None,
            bills_excluded=len(excluded),
            bills_period=f"{min(periods)} to {max(periods)}" if periods else None,
            monthly_bill_cost_thb=round(float(counted["amount_thb"].sum()) / months, 2) if months else None,
            excluded_types=sorted(excluded["bill_type"].astype(str).unique()),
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


def assess_obligations(bills, liabilities, roster, as_of, coverage=None) -> pd.DataFrame:
    """One row per rostered shop with its bill record and existing business loans.

    `coverage` is accepted for the shared signature but not needed yet.
    """
    as_of_day = date.fromisoformat(str(as_of)[:10])
    bill_info = _bill_rows(bills, as_of_day)
    loan_info = _liability_rows(liabilities)
    rows = []
    for vendor_id in _records(roster)["vendor_id"]:
        bill = bill_info.get(vendor_id, {})
        loan = loan_info.get(vendor_id, {})
        notes = []
        if not bill.get("bills_counted"):
            notes.append("No business bills supplied")
        if bill.get("bills_excluded"):
            notes.append(f"{bill['bills_excluded']} bill(s) excluded because the account is not in the shop's name "
                         f"({', '.join(bill['excluded_types'])})")
        if loan.get("informal_debt_thb"):
            notes.append(f"Declared informal business debt of ฿{loan['informal_debt_thb']:,.0f}")
        rows.append(dict(
            vendor_id=vendor_id,
            bills_counted=int(bill.get("bills_counted", 0)),
            bills_on_time=int(bill.get("bills_on_time", 0)),
            bills_on_time_share=bill.get("bills_on_time_share"),
            bills_excluded=int(bill.get("bills_excluded", 0)),
            bills_period=bill.get("bills_period"),
            monthly_bill_cost_thb=bill.get("monthly_bill_cost_thb"),
            existing_repayments_thb=loan.get("existing_repayments_thb", 0.0),
            outstanding_business_debt_thb=loan.get("outstanding_business_debt_thb", 0.0),
            informal_debt_thb=loan.get("informal_debt_thb", 0.0),
            liabilities=loan.get("liabilities", []),
            obligation_notes=notes,
        ))
    return pd.DataFrame(rows, columns=OBLIGATION_COLUMNS)
