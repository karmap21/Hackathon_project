"""Daily history and cycle-aware income measurements for the score.

Owner: Yash.

Inputs (MASTER.md, "Shared data contract"; lists of dicts or DataFrames):
    roster          vendor_id, store_name, stall_type, district
    accepted_sales  tx_id, vendor_id, date, amount, source_type   (Rishabh's accepted income rows)
    coverage        vendor_id, coverage_start, coverage_end        (inclusive)
    as_of           last day of the observation window, e.g. "2026-10-31"

Income streams. Each accepted row has a `source_type`. Only types in ELIGIBLE_SOURCE_TYPES count.
The demo uses `business_sale`; `harvest_payment` shows how a seasonal earner fits the same logic.
`wage_income` is accepted only because Rishabh's mixed_accounts.py emits it solely for wages from a
verified employer. Unverified "employers" never reach this module.

Business transactions come from Rishabh: classify_receipts() for merchant settlements, or the
income ledger from classify_mixed_account() for personal accounts.

Bills come from Adi: views/verify.bill_rows() reads the due and paid dates off each uploaded bill
proof. summarise_bills() judges punctuality from those dates. See its docstring for the rule.

Window. The months_window calendar months ending on as_of (default 6: 1 May to 31 Oct 2026).
A day inside the window and the shop's coverage is "covered". A covered day with no income is 0.
A day outside coverage is unknown (NaN), never 0.

Cycle-aware regularity. We judge each shop against its own rhythm, not the calendar:
    1. Typical gap between income days -> cycle: up to 7 days "weekly", up to 35 "monthly",
       longer "payment" (e.g. a farmer paid each harvest).
    2. Weekly/monthly: split covered time into whole weeks (Mon-Sun) or whole calendar months.
       period_coverage    = share of those periods with any income.
       period_variation   = std dev / mean of the period totals, after dividing each period by the
                            stall type's seasonal index (Rishabh's seasonality.py, flat if absent),
                            so an expected rainy-season dip is not read as irregular.
    3. Payment cycle: expected payments = covered days / typical gap (rounded).
       period_coverage    = payments received / payments expected (max 1).
       period_variation   = std dev / mean of the payment amounts.
    cycles_observed counts whole periods (weekly/monthly) or payments (payment cycle).
    4. Several income streams (e.g. daily sales plus a monthly wage) are each measured on their own
       cycle, then combined, weighted by each stream's share of income. Adding a monthly wage to
       weekly sales would otherwise make the weekly totals spike and look irregular. A shop with a
       single stream gets exactly the single-stream result. The seasonal index applies to sales only.
       Per-stream detail is in the `income_streams` column.

history_sufficient = at least MIN_COVERED_DAYS covered days, positive income, and at least
MIN_CYCLES cycles observed. Insufficient rows are not scored.

The contract columns avg_daily_income, volatility_ratio, income_trend, active_days_pct,
round_payment_share and monthly_receipts_thb are still produced for the UI, review and policy.
They are not used in the score.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .obligations import confirmed

try:  # Rishabh's stall-type seasonal profiles. Falls back to flat until his branch is merged.
    from .seasonality import monthly_index
except ImportError:  # pragma: no cover - depends on merge order
    def monthly_index(stall_type, month: int) -> float:
        return 1.0

ELIGIBLE_SOURCE_TYPES = {"business_sale", "harvest_payment", "wage_income"}
BILL_MINOR_LATE_DAYS = 30   # paid 1-29 days late -> half credit; 30+ days late or unpaid -> none
BILL_RECENT_MONTHS = 3      # bills due in the last 3 months count double
BILL_COLUMNS = ["vendor_id", "bills_counted", "bills_on_time", "bills_late_minor", "bills_late_major",
                "bills_on_time_score", "bills_period"]
MIN_COVERED_DAYS = 90
MIN_CYCLES = 2
WINDOW_MONTHS = 6
WEEKLY_MAX_GAP_DAYS = 7
MONTHLY_MAX_GAP_DAYS = 35
ROUND_UNIT_THB = 100

FEATURE_COLUMNS = [
    "vendor_id",
    # Used by the score
    "cycle", "typical_gap_days", "cycles_observed", "periods_with_income",
    "period_coverage", "period_variation", "covered_days", "history_sufficient",
    # Contract columns for UI, review and policy (not scored)
    "avg_daily_income", "volatility_ratio", "income_trend", "active_days_pct",
    "round_payment_share", "monthly_receipts_thb",
    # Supporting measurements for reasons and the export
    "active_days", "observed_gross_receipts_thb", "covered_start", "covered_end",
    "window_start", "window_end",
]


def _frame(table) -> pd.DataFrame:
    return table.copy() if isinstance(table, pd.DataFrame) else pd.DataFrame(list(table))


def observation_window(as_of, months: int = WINDOW_MONTHS) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Inclusive (start, end) of the window ending on as_of."""
    end = pd.Timestamp(str(as_of)[:10])
    start = end - pd.DateOffset(months=months) + pd.Timedelta(days=1)
    return start, end


def _validate(roster: pd.DataFrame, sales: pd.DataFrame, coverage: pd.DataFrame) -> None:
    known = set(roster["vendor_id"])
    if roster["vendor_id"].duplicated().any():
        raise ValueError("Roster has duplicate vendor_id values")
    if sales.empty:
        return
    dup = sales.loc[sales["tx_id"].duplicated(), "tx_id"]
    if not dup.empty:
        raise ValueError(f"Duplicate tx_id in accepted sales: {sorted(dup.unique())[:5]}")
    for name, table in (("Accepted sales", sales), ("Coverage", coverage)):
        unknown = set(table["vendor_id"]) - known
        if unknown:
            raise ValueError(f"{name} reference unknown vendor_id: {sorted(unknown)[:5]}")
    if coverage["vendor_id"].duplicated().any():
        raise ValueError("Expected one contiguous coverage interval per vendor_id")
    if (sales["amount"] <= 0).any():
        raise ValueError("Accepted income rows must have positive amounts")
    bad = sales.loc[~sales["source_type"].isin(ELIGIBLE_SOURCE_TYPES), "source_type"]
    if not bad.empty:
        raise ValueError(f"Income type not enabled for scoring: {sorted(bad.unique())}")


def build_daily(roster, accepted_sales, coverage, as_of, months: int = WINDOW_MONTHS) -> pd.DataFrame:
    """One row per vendor_id and window date: vendor_id, date (ISO), gross_receipts_thb, covered."""
    roster, sales, cov = _frame(roster), _frame(accepted_sales), _frame(coverage)
    if sales.empty:
        sales = pd.DataFrame(columns=["tx_id", "vendor_id", "date", "amount", "source_type"])
    _validate(roster, sales, cov)
    sales["date"] = pd.to_datetime(sales["date"].astype(str).str[:10])
    cov["coverage_start"] = pd.to_datetime(cov["coverage_start"].astype(str).str[:10])
    cov["coverage_end"] = pd.to_datetime(cov["coverage_end"].astype(str).str[:10])

    start, end = observation_window(as_of, months)
    grid = pd.MultiIndex.from_product(
        [roster["vendor_id"], pd.date_range(start, end, freq="D")], names=["vendor_id", "date"])
    daily = pd.DataFrame(index=grid).reset_index()
    daily = daily.merge(cov[["vendor_id", "coverage_start", "coverage_end"]], on="vendor_id", how="left")
    daily["covered"] = (daily["date"] >= daily["coverage_start"]) & (daily["date"] <= daily["coverage_end"])

    totals = sales.groupby(["vendor_id", "date"], as_index=False)["amount"].sum()
    daily = daily.merge(totals, on=["vendor_id", "date"], how="left")
    daily["gross_receipts_thb"] = np.where(daily["covered"], daily["amount"].fillna(0.0).astype(float), np.nan)
    daily["date"] = daily["date"].dt.strftime("%Y-%m-%d")
    return daily[["vendor_id", "date", "gross_receipts_thb", "covered"]]


def _cv(values: np.ndarray) -> float:
    """Coefficient of variation (population std / mean). NaN when unmeasurable."""
    if len(values) < 2 or values.mean() <= 0:
        return np.nan
    return float(values.std(ddof=0) / values.mean())


def _whole_periods(cov: pd.DataFrame, cycle: str, stall_type) -> pd.DataFrame:
    """Totals per whole week or whole calendar month, seasonally adjusted."""
    if cycle == "weekly":
        key = cov["date"] - pd.to_timedelta(cov["date"].dt.day_of_week, unit="D")  # Monday
        length = pd.Series(7, index=cov.index)
        month = (key + pd.Timedelta(days=3)).dt.month  # month of the week's Thursday
    else:
        key = cov["date"].dt.to_period("M").dt.start_time
        length = cov["date"].dt.days_in_month
        month = cov["date"].dt.month
    grouped = cov.assign(key=key, length=length, month=month).groupby("key").agg(
        days=("date", "size"), length=("length", "first"), month=("month", "first"),
        total=("gross_receipts_thb", "sum"))
    whole = grouped[grouped["days"] == grouped["length"]].copy()
    whole["adjusted"] = [t / monthly_index(stall_type, int(m)) for t, m in zip(whole["total"], whole["month"])]
    return whole


def _regularity(cov: pd.DataFrame, stall_type) -> dict:
    out = dict(cycle=None, typical_gap_days=np.nan, cycles_observed=0, periods_with_income=0,
               period_coverage=np.nan, period_variation=np.nan,
               periods_start=cov["date"].min() if len(cov) else pd.NaT,
               periods_end=cov["date"].max() if len(cov) else pd.NaT)
    income_days = cov.loc[cov["gross_receipts_thb"] > 0, "date"]
    if len(income_days) < 2:
        out["cycles_observed"] = len(income_days)
        return out
    gap = float(np.median(np.diff(income_days.to_numpy()).astype("timedelta64[D]").astype(int)))
    out["typical_gap_days"] = gap
    if gap <= MONTHLY_MAX_GAP_DAYS:
        cycle = "weekly" if gap <= WEEKLY_MAX_GAP_DAYS else "monthly"
        whole = _whole_periods(cov, cycle, stall_type)
        out.update(cycle=cycle, cycles_observed=len(whole), periods_with_income=int((whole["total"] > 0).sum()))
        if len(whole):
            out["periods_start"] = whole.index.min()
            out["periods_end"] = whole.index.max() + pd.Timedelta(days=int(whole["length"].iloc[-1]) - 1)
            out["period_coverage"] = float((whole["total"] > 0).mean())
            out["period_variation"] = _cv(whole["adjusted"].to_numpy(dtype=float))
    else:
        amounts = cov.loc[cov["gross_receipts_thb"] > 0, "gross_receipts_thb"].to_numpy(dtype=float)
        expected = max(1, int(round(len(cov) / gap)))
        out.update(cycle="payment", cycles_observed=len(amounts), periods_with_income=len(amounts),
                   period_coverage=min(1.0, len(amounts) / expected), period_variation=_cv(amounts))
        out["payments_expected"] = expected
    return out


STREAM_KEYS = ("cycle", "typical_gap_days", "cycles_observed", "periods_with_income", "period_coverage",
               "period_variation", "periods_start", "periods_end", "payments_expected")


def _weighted(values_and_weights) -> float:
    """Weighted mean over the measurable values only, weights renormalised. NaN if none."""
    pairs = [(v, w) for v, w in values_and_weights if v is not None and not pd.isna(v) and w > 0]
    if not pairs:
        return np.nan
    return float(sum(v * w for v, w in pairs) / sum(w for _, w in pairs))


def _income_regularity(cov: pd.DataFrame, vendor_sales: pd.DataFrame, stall_type) -> dict:
    """Regularity per income stream, combined by income share. One stream = plain _regularity()."""
    streams = sorted(vendor_sales["source_type"].unique()) if len(vendor_sales) else []
    if len(streams) <= 1:
        out = _regularity(cov, stall_type if streams in ([], ["business_sale"]) else None)
        out["income_streams"] = [dict(stream=s, share=1.0, **{k: out.get(k) for k in STREAM_KEYS})
                                 for s in streams]
        return out

    totals = vendor_sales.groupby("source_type")["amount"].sum()
    by_day = vendor_sales.groupby(["source_type", "date"])["amount"].sum()
    parts = []
    for s in streams:
        daily_s = by_day.loc[s]
        cov_s = cov[["date"]].assign(gross_receipts_thb=cov["date"].map(daily_s).fillna(0.0).to_numpy())
        r = _regularity(cov_s, stall_type if s == "business_sale" else None)
        parts.append(dict(stream=s, share=float(totals[s] / totals.sum()), **{k: r.get(k) for k in STREAM_KEYS}))
    parts.sort(key=lambda p: -p["share"])
    lead = parts[0]
    return dict(
        cycle="mixed", typical_gap_days=np.nan,
        cycles_observed=max(p["cycles_observed"] for p in parts),
        periods_with_income=lead["periods_with_income"],
        period_coverage=_weighted((p["period_coverage"], p["share"]) for p in parts),
        period_variation=_weighted((p["period_variation"], p["share"]) for p in parts),
        periods_start=min(p["periods_start"] for p in parts if not pd.isna(p["periods_start"])),
        periods_end=max(p["periods_end"] for p in parts if not pd.isna(p["periods_end"])),
        income_streams=parts)


def _contract_measures(cov: pd.DataFrame, group: pd.DataFrame, amounts: np.ndarray) -> dict:
    y = cov["gross_receipts_thb"].to_numpy(dtype=float)
    n = len(y)
    mean = float(y.mean()) if n else np.nan
    x = (cov["date"] - cov["date"].min()).dt.days.to_numpy(dtype=float) if n else np.array([])
    trend = float(np.polyfit(x, y, 1)[0]) if n >= 2 else np.nan

    monthly = np.nan
    months = group.assign(month=group["date"].dt.to_period("M"))
    whole = [m for m, g in months.groupby("month") if g["covered"].all() and len(g) == m.days_in_month]
    if whole:
        monthly = float(months[months["month"].isin(whole)].groupby("month")["gross_receipts_thb"].sum().mean())

    return dict(
        avg_daily_income=mean,
        volatility_ratio=float(y.std(ddof=0) / mean) if n and mean > 0 else np.nan,
        income_trend=trend,
        active_days_pct=float((y > 0).mean()) if n else np.nan,
        round_payment_share=float(np.isclose(amounts % ROUND_UNIT_THB, 0).mean()) if len(amounts) else np.nan,
        monthly_receipts_thb=monthly,
        active_days=int((y > 0).sum()),
        observed_gross_receipts_thb=float(y.sum()) if n else 0.0,
    )


def build_features(roster, accepted_sales, coverage, as_of, months: int = WINDOW_MONTHS):
    """Return (daily, features). features has exactly one row per rostered vendor_id."""
    roster = _frame(roster)
    daily = build_daily(roster, accepted_sales, coverage, as_of, months)
    start, end = observation_window(as_of, months)

    work = daily.assign(date=pd.to_datetime(daily["date"]))
    sales = _frame(accepted_sales)
    if not sales.empty:
        sales["date"] = pd.to_datetime(sales["date"].astype(str).str[:10])
        sales = sales.merge(work.loc[work["covered"], ["vendor_id", "date"]], on=["vendor_id", "date"])
    sales_by_vendor = {} if sales.empty else dict(tuple(sales.groupby("vendor_id")))
    no_sales = pd.DataFrame(columns=["vendor_id", "date", "amount", "source_type"])
    stall_types = dict(zip(roster["vendor_id"], roster.get("stall_type", pd.Series([None] * len(roster)))))

    rows = []
    for vendor_id, group in work.groupby("vendor_id", sort=False):
        cov = group[group["covered"]]
        row = dict(vendor_id=vendor_id, covered_days=len(cov),
                   covered_start=cov["date"].min() if len(cov) else pd.NaT,
                   covered_end=cov["date"].max() if len(cov) else pd.NaT)
        vendor_sales = sales_by_vendor.get(vendor_id, no_sales)
        row.update(_income_regularity(cov, vendor_sales, stall_types.get(vendor_id)))
        row.update(_contract_measures(cov, group, vendor_sales["amount"].to_numpy(dtype=float)))
        row["history_sufficient"] = bool(
            row["covered_days"] >= MIN_COVERED_DAYS
            and row["observed_gross_receipts_thb"] > 0
            and row["cycles_observed"] >= MIN_CYCLES)
        rows.append(row)

    features = pd.DataFrame(rows)
    features["window_start"], features["window_end"] = start, end
    extra = [c for c in features.columns if c not in FEATURE_COLUMNS]
    features = roster[["vendor_id"]].merge(features[FEATURE_COLUMNS + extra], on="vendor_id", how="left")
    return daily, features


def summarise_bills(bills, as_of, months: int = WINDOW_MONTHS, *, window_start=None) -> pd.DataFrame:
    """Judge how punctually each shop paid its verified bills. One row per shop with bills.

    Input: Adi's views/verify.bill_rows() output (vendor_id, bill_id, period, due_date, paid_date,
    verified, account_matches_shop, ...). A bill counts only if its proof is verified and, when the
    column is present, the account is in the shop's name. Only bills due inside the observation
    window count. A bill that is unpaid and not yet due is skipped. Adi's own on_time/days_late
    columns are ignored: lateness is recomputed from the two dates so every bill follows one rule.

    Credit per bill:  paid on or before the due date -> 1.0
                      paid 1-29 days late, or unpaid and under 30 days overdue -> 0.5
                      paid 30+ days late, or unpaid and 30+ days overdue -> 0.0
    Bills due in the last BILL_RECENT_MONTHS months count double.
    bills_on_time_score = weighted average credit (0..1). The scorer turns it into 0-100 points.
    """
    frame = _frame(bills) if bills is not None else pd.DataFrame()
    if frame.empty:
        return pd.DataFrame(columns=BILL_COLUMNS)
    keep = frame["verified"].map(confirmed)
    if "account_matches_shop" in frame.columns:
        keep &= frame["account_matches_shop"].map(confirmed)
    frame = frame[keep].copy()
    start, end = observation_window(as_of, months)
    if window_start is not None:
        start = pd.Timestamp(window_start)
    recent_from = end - pd.DateOffset(months=BILL_RECENT_MONTHS)
    frame["due"] = pd.to_datetime(frame["due_date"].astype(str).str[:10])
    frame["paid"] = pd.to_datetime(frame["paid_date"].where(frame["paid_date"].notna()).astype("string").str[:10])
    frame["paid"] = frame["paid"].where(frame["paid"] <= end)
    frame = frame[(frame["due"] >= start) & (frame["due"] <= end)]
    frame = frame[frame["paid"].notna() | (frame["due"] < end)]  # skip unpaid bills not yet due
    if frame.empty:
        return pd.DataFrame(columns=BILL_COLUMNS)

    days_late = ((frame["paid"].fillna(end) - frame["due"]).dt.days).clip(lower=0)
    frame["credit"] = np.select([days_late == 0, days_late < BILL_MINOR_LATE_DAYS], [1.0, 0.5], 0.0)
    frame["weight"] = np.where(frame["due"] > recent_from, 2.0, 1.0)
    rows = []
    for vendor_id, g in frame.groupby("vendor_id"):
        periods = sorted(str(p) for p in g["period"].dropna())
        rows.append(dict(
            vendor_id=vendor_id, bills_counted=len(g),
            bills_on_time=int((g["credit"] == 1.0).sum()),
            bills_late_minor=int((g["credit"] == 0.5).sum()),
            bills_late_major=int((g["credit"] == 0.0).sum()),
            bills_on_time_score=float((g["credit"] * g["weight"]).sum() / g["weight"].sum()),
            bills_period=f"{periods[0]} to {periods[-1]}" if periods else None))
    return pd.DataFrame(rows, columns=BILL_COLUMNS)
