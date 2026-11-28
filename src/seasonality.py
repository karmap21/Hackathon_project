"""Stall-type seasonal profiles. Demo assumptions, never observed data.

Owner: Rishabh. Each profile gives an index per calendar month with mean 1.0.
An index of 0.85 means the stall usually sells 15% less than its average
month. Bangkok's rainy season runs roughly June to October, which hits cold
drinks and outdoor snacks hardest. Flowers peak around Valentine's Day,
Songkran and Mother's Day (12 August).

review.py divides daily receipts by the month's index so an expected seasonal
change does not look like a surge or a collapse. policy.py (next) uses the
quietest month to cap the loan.
"""
from __future__ import annotations

import pandas as pd

FLAT = (1.0,) * 12

_RAW_PROFILES = {
    #            Jan   Feb   Mar   Apr   May   Jun   Jul   Aug   Sep   Oct   Nov   Dec
    "Juice":   (1.10, 1.15, 1.25, 1.25, 1.00, 0.90, 0.85, 0.85, 0.80, 0.85, 0.95, 1.05),
    "Tea":     (1.10, 1.15, 1.25, 1.25, 1.00, 0.90, 0.85, 0.85, 0.80, 0.85, 0.95, 1.05),
    "Som tam": (1.10, 1.10, 1.15, 1.10, 1.00, 0.95, 0.90, 0.85, 0.80, 0.85, 1.10, 1.10),
    "Flowers": (0.90, 1.30, 0.90, 1.10, 0.90, 0.90, 1.00, 1.20, 0.90, 0.90, 1.00, 1.00),
}


def _normalise(indices) -> tuple[float, ...]:
    if len(indices) != 12 or min(indices) <= 0:
        raise ValueError("A seasonal profile needs 12 positive monthly indices")
    mean = sum(indices) / 12
    return tuple(value / mean for value in indices)


SEASONAL_PROFILES: dict[str, tuple[float, ...]] = {
    stall_type: _normalise(indices) for stall_type, indices in _RAW_PROFILES.items()
}


def profile_for(stall_type) -> tuple[float, ...]:
    """Monthly indices for a stall type. Unknown types fall back to flat."""
    return SEASONAL_PROFILES.get(stall_type, FLAT)


def monthly_index(stall_type, month: int) -> float:
    """Index for calendar month 1-12."""
    return profile_for(stall_type)[month - 1]


def low_season_index(stall_type) -> float:
    """The quietest month's index, used to keep repayments affordable all year."""
    return min(profile_for(stall_type))


SEASONAL_COLUMNS = [
    "vendor_id", "covered_days", "whole_months", "monthly_receipts_thb",
    "seasonal_baseline_thb", "low_season_index", "low_season_monthly_receipts_thb",
]


def seasonal_receipts(daily, roster) -> pd.DataFrame:
    """Monthly receipts per shop, raw and seasonally adjusted.

    `daily` is review.covered_daily() output (covered days only). A month
    counts only if every one of its days is covered. For each whole month,
    receipts are divided by that month's index. The mean of those is the
    seasonal baseline, and baseline x quietest index is what the shop should
    take in during its worst month. Null when no month is wholly covered.
    """
    frame = daily.copy() if isinstance(daily, pd.DataFrame) else pd.DataFrame(list(daily))
    stall_types = {row.vendor_id: row.stall_type for row in
                   (roster if isinstance(roster, pd.DataFrame) else pd.DataFrame(list(roster))).itertuples(index=False)}
    rows = []
    if not frame.empty:
        frame["month"] = frame["date"].str[:7]
        when = pd.to_datetime(frame["date"])
        frame["days_in_month"] = when.dt.days_in_month
        frame["month_number"] = when.dt.month
    groups = dict(tuple(frame.groupby("vendor_id"))) if not frame.empty else {}
    for vendor_id, stall_type in stall_types.items():
        rows_v = groups.get(vendor_id)
        covered_days = 0 if rows_v is None else len(rows_v)
        whole = []
        if rows_v is not None:
            months = rows_v.groupby("month").agg(
                days=("date", "size"), expected=("days_in_month", "first"),
                month_number=("month_number", "first"), total=("gross_receipts_thb", "sum"))
            whole = [(row.total, row.month_number) for row in months.itertuples() if row.days == row.expected]
        if whole:
            raw_mean = sum(total for total, _ in whole) / len(whole)
            baseline = sum(total / monthly_index(stall_type, month) for total, month in whole) / len(whole)
            low = baseline * low_season_index(stall_type)
        else:
            raw_mean = baseline = low = None
        rows.append(dict(
            vendor_id=vendor_id, covered_days=covered_days, whole_months=len(whole),
            monthly_receipts_thb=None if raw_mean is None else round(raw_mean, 2),
            seasonal_baseline_thb=None if baseline is None else round(baseline, 2),
            low_season_index=round(low_season_index(stall_type), 4),
            low_season_monthly_receipts_thb=None if low is None else round(low, 2),
        ))
    return pd.DataFrame(rows, columns=SEASONAL_COLUMNS)
