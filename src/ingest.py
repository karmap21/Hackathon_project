"""Validate raw fixture tables before any module aggregates them.

Owner: Rishabh. Input is Diya's lists of records (or DataFrames). Output is
typed pandas DataFrames. Structural problems raise IngestError so a bad file
fails loudly instead of quietly changing a score.
"""
from __future__ import annotations

import pandas as pd

INFLOW_COLUMNS = (
    "tx_id", "vendor_id", "date", "amount", "claimed_type", "source_channel", "evidence_ref",
)
EVIDENCE_COLUMNS = ("vendor_id", "evidence_ref", "amount", "evidence_type")
CLAIMED_TYPES = {"business_sale", "personal_transfer"}


class IngestError(ValueError):
    """Raised when an input table cannot be trusted structurally."""


def _frame(records, columns, table) -> pd.DataFrame:
    frame = records.copy() if isinstance(records, pd.DataFrame) else pd.DataFrame(list(records))
    missing = [column for column in columns if column not in frame.columns]
    if missing:
        if frame.empty:
            return pd.DataFrame(columns=list(columns))
        raise IngestError(f"{table} is missing columns: {', '.join(missing)}")
    return frame


def amount_satang(amounts: pd.Series) -> pd.Series:
    """THB amounts as integer satang, so joins never compare floats."""
    return (pd.to_numeric(amounts) * 100).round().astype("int64")


def _iso_dates(values: pd.Series, table: str) -> pd.Series:
    parsed = pd.to_datetime(values, format="%Y-%m-%d", errors="coerce")
    if parsed.isna().any():
        bad = values[parsed.isna()].astype(str).head(3).tolist()
        raise IngestError(f"{table} has dates that are not YYYY-MM-DD: {bad}")
    return parsed.dt.strftime("%Y-%m-%d")


def prepare_inflows(raw_inflows, roster=None, coverage=None) -> pd.DataFrame:
    """Return validated inflows with `amount_satang` and `within_coverage` columns.

    Rejects duplicate transaction IDs, blank IDs, unknown vendors (when a roster
    is given), non-positive or non-numeric amounts, bad dates and unknown claim
    types. Inflows dated outside the shop's statement coverage are kept but
    marked, so the classifier can leave them out of sales.
    """
    frame = _frame(raw_inflows, INFLOW_COLUMNS, "raw_inflows")
    if frame.empty:
        return frame.assign(amount_satang=pd.Series(dtype="int64"),
                            within_coverage=pd.Series(dtype=bool))

    for column in ("tx_id", "vendor_id"):
        if frame[column].isna().any() or (frame[column].astype(str).str.strip() == "").any():
            raise IngestError(f"raw_inflows has blank {column} values")
    duplicates = frame.loc[frame["tx_id"].duplicated(), "tx_id"]
    if not duplicates.empty:
        raise IngestError(f"raw_inflows has duplicate tx_id values: {duplicates.head(3).tolist()}")

    amounts = pd.to_numeric(frame["amount"], errors="coerce")
    if amounts.isna().any() or (amounts <= 0).any():
        bad = frame.loc[amounts.isna() | (amounts <= 0), "tx_id"].head(3).tolist()
        raise IngestError(f"raw_inflows has missing or non-positive amounts: {bad}")
    frame["amount"] = amounts
    frame["amount_satang"] = amount_satang(amounts)
    frame["date"] = _iso_dates(frame["date"], "raw_inflows")

    unknown_claims = set(frame["claimed_type"].dropna()) - CLAIMED_TYPES
    if unknown_claims or frame["claimed_type"].isna().any():
        raise IngestError(f"raw_inflows has unknown claimed_type values: {sorted(unknown_claims) or ['<blank>']}")

    if roster is not None:
        known = set(_frame(roster, ("vendor_id",), "roster")["vendor_id"])
        unknown = sorted(set(frame["vendor_id"]) - known)
        if unknown:
            raise IngestError(f"raw_inflows refers to vendors missing from the roster: {unknown[:3]}")

    frame["within_coverage"] = True
    if coverage is not None:
        cover = _frame(coverage, ("vendor_id", "coverage_start", "coverage_end"), "coverage")
        cover = cover[["vendor_id", "coverage_start", "coverage_end"]]
        if cover["vendor_id"].duplicated().any():
            raise IngestError("coverage has more than one interval for a vendor")
        merged = frame[["vendor_id", "date"]].merge(cover, on="vendor_id", how="left")
        frame["within_coverage"] = (
            merged["coverage_start"].notna()
            & (merged["coverage_start"] <= merged["date"])
            & (merged["date"] <= merged["coverage_end"])
        ).to_numpy()
    return frame.reset_index(drop=True)


def prepare_evidence(sale_evidence) -> pd.DataFrame:
    """Return evidence with `amount_satang`. Exact duplicate rows are collapsed."""
    frame = _frame(sale_evidence, EVIDENCE_COLUMNS, "sale_evidence")
    frame = frame.dropna(subset=["evidence_ref"])
    if frame.empty:
        return frame.assign(amount_satang=pd.Series(dtype="int64"))
    amounts = pd.to_numeric(frame["amount"], errors="coerce")
    if amounts.isna().any():
        raise IngestError("sale_evidence has non-numeric amounts")
    frame["amount"] = amounts
    frame["amount_satang"] = amount_satang(amounts)
    keys = ["vendor_id", "evidence_ref", "amount_satang", "evidence_type"]
    return frame.drop_duplicates(subset=keys).reset_index(drop=True)
