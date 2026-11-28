"""Decide which applications a person must look at before any automatic offer.

Owner: Rishabh. One row per rostered shop. A shop is referred for manual
review when either:

1. Conflicting claim: an inflow the shop called a sale is a personal transfer
   according to its source record (from classify.py), or a gaming flag from
   mixed_accounts.py (money sent back to the payer, a large new regular payer,
   or a declared employer whose payments don't look like pay).
2. Concentration plus surge: the largest commercial buyer takes more than 50%
   of sales AND the mean of the final 14 days is more than twice the earlier
   mean. The earlier period needs at least 28 covered days and a positive mean.

Means are over covered days, so a covered day with no sales counts as zero and
an uncovered day is left out. Daily receipts are divided by the stall type's
seasonal index first, so an expected seasonal change alone never refers a shop.
A measure that cannot be calculated is reported as unavailable, never as zero.
Thresholds are demo settings.
"""
from __future__ import annotations

from datetime import date, timedelta

import pandas as pd

from .seasonality import monthly_index

BUYER_SHARE_THRESHOLD = 0.50
SURGE_RATIO_THRESHOLD = 2.0
FINAL_WINDOW_DAYS = 14
MIN_BASELINE_DAYS = 28

REVIEW_COLUMNS = [
    "vendor_id", "review_required", "review_reasons", "top_business_buyer_share",
    "final14_to_baseline_ratio", "final14_mean_thb", "baseline_mean_thb", "baseline_days",
    "conflicting_claims", "measurement_notes",
]


def _records(table) -> pd.DataFrame:
    return table.copy() if isinstance(table, pd.DataFrame) else pd.DataFrame(list(table))


def _thb(value: float) -> str:
    return f"฿{value:,.0f}"


def covered_daily(accepted_sales, coverage, as_of) -> pd.DataFrame:
    """Daily gross receipts per shop over covered dates up to `as_of`.

    Columns: vendor_id, date (ISO string), gross_receipts_thb, covered (always
    True here). Covered days with no sales are 0. Uncovered days are absent.
    Yash's features.py can reuse or replace this so both modules agree.
    """
    end_limit = date.fromisoformat(str(as_of)[:10])
    sales = _records(accepted_sales)
    totals = {}
    if not sales.empty:
        grouped = sales.groupby(["vendor_id", "date"])["amount"].sum()
        totals = grouped.to_dict()
    rows = []
    for cover in _records(coverage).itertuples(index=False):
        start = date.fromisoformat(str(cover.coverage_start)[:10])
        end = min(date.fromisoformat(str(cover.coverage_end)[:10]), end_limit)
        day = start
        while day <= end:
            iso = day.isoformat()
            rows.append((cover.vendor_id, iso, float(totals.get((cover.vendor_id, iso), 0.0)), True))
            day += timedelta(days=1)
    return pd.DataFrame(rows, columns=["vendor_id", "date", "gross_receipts_thb", "covered"])


def _surge(days: pd.DataFrame, stall_type, as_of: date):
    """Return (ratio, final_mean, baseline_mean, baseline_days, note) on seasonally adjusted receipts."""
    if days.empty:
        return None, None, None, 0, "No covered days, so the sales trend is unavailable"
    when = pd.to_datetime(days["date"])
    adjusted = days["gross_receipts_thb"].to_numpy() / [monthly_index(stall_type, m) for m in when.dt.month]
    final_start = pd.Timestamp(as_of - timedelta(days=FINAL_WINDOW_DAYS - 1))
    in_final = (when >= final_start).to_numpy()
    final, baseline = adjusted[in_final], adjusted[~in_final]
    final_mean = float(final.mean()) if len(final) else None
    baseline_mean = float(baseline.mean()) if len(baseline) else None
    if final_mean is None:
        return None, None, baseline_mean, len(baseline), "No covered days in the final 14 days"
    if len(baseline) < MIN_BASELINE_DAYS:
        return None, final_mean, baseline_mean, len(baseline), (
            f"Only {len(baseline)} covered days before the final 14 (need {MIN_BASELINE_DAYS}), "
            "so the sales trend is unavailable")
    if not baseline_mean or baseline_mean <= 0:
        return None, final_mean, baseline_mean, len(baseline), "No sales before the final 14 days"
    return final_mean / baseline_mean, final_mean, baseline_mean, len(baseline), None


def review_payments(accepted_sales, classification_audit, trade_summaries, coverage, roster, as_of,
                    pattern_flags=None):
    """Return one review row per rostered shop. See the module docstring for the rules.

    `pattern_flags` is the fifth output of mixed_accounts.classify_mixed_account
    (round trips, new large regular payers, declared employers that don't look
    like employers). Each flag refers the shop with its plain-English detail.
    """
    as_of_day = date.fromisoformat(str(as_of)[:10])
    roster = _records(roster)
    daily = covered_daily(accepted_sales, coverage, as_of)
    by_vendor = {vendor: frame for vendor, frame in daily.groupby("vendor_id")}

    audit = _records(classification_audit)
    conflicts = (audit.loc[audit["conflicting_claim"].astype(bool)].groupby("vendor_id").agg(
        count=("tx_id", "size"), thb=("amount", "sum")) if not audit.empty
        else pd.DataFrame(columns=["count", "thb"]))

    shares = {}
    for row in _records(trade_summaries).itertuples(index=False):
        value = row.top_business_buyer_share
        shares[row.vendor_id] = None if value is None or pd.isna(value) else float(value)

    gaming = {}
    for flag in _records(pattern_flags or []).to_dict(orient="records"):
        gaming.setdefault(flag["vendor_id"], []).append(flag["detail"])

    window = f"{(as_of_day - timedelta(days=FINAL_WINDOW_DAYS - 1)).isoformat()} to {as_of_day.isoformat()}"
    rows = []
    for shop in roster.itertuples(index=False):
        vendor_id = shop.vendor_id
        reasons, notes = [], []
        empty = daily.iloc[0:0]
        ratio, final_mean, baseline_mean, baseline_days, note = _surge(
            by_vendor.get(vendor_id, empty), shop.stall_type, as_of_day)
        if note:
            notes.append(note)

        conflict_count = int(conflicts.loc[vendor_id, "count"]) if vendor_id in conflicts.index else 0
        if conflict_count:
            amount = float(conflicts.loc[vendor_id, "thb"])
            reasons.append(
                f"{conflict_count} inflow{'s' if conflict_count > 1 else ''} worth {_thb(amount)} "
                "claimed as sales, but the source records show personal transfers")

        reasons.extend(gaming.get(vendor_id, []))

        share = shares.get(vendor_id)
        if share is None:
            notes.append("Largest business buyer's share is unavailable")
        elif ratio is not None and share > BUYER_SHARE_THRESHOLD and ratio > SURGE_RATIO_THRESHOLD:
            reasons.append(
                f"One business buyer accounts for {share:.0%} of sales, and seasonally adjusted daily "
                f"sales in {window} averaged {ratio:.1f}× the earlier {baseline_days} covered days "
                f"({_thb(final_mean)} vs {_thb(baseline_mean)} a day)")

        rows.append(dict(
            vendor_id=vendor_id,
            review_required=bool(reasons),
            review_reasons=reasons,
            top_business_buyer_share=share,
            final14_to_baseline_ratio=None if ratio is None else round(ratio, 4),
            final14_mean_thb=None if final_mean is None else round(final_mean, 2),
            baseline_mean_thb=None if baseline_mean is None else round(baseline_mean, 2),
            baseline_days=int(baseline_days),
            conflicting_claims=conflict_count,
            measurement_notes=notes,
        ))
    return pd.DataFrame(rows, columns=REVIEW_COLUMNS)
