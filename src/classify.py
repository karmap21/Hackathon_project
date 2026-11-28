"""Separate business sales from personal transfers before anything is scored.

Owner: Rishabh. Each inflow is matched to its source record on
(vendor_id, evidence_ref, amount). The shop's own claim is never enough on its
own: only a matching merchant settlement makes an inflow a business sale.

| Shop claims        | Source record says   | Classification     | Conflicting claim |
|--------------------|----------------------|--------------------|-------------------|
| business_sale      | merchant_settlement  | business_sale      | no                |
| personal_transfer  | personal_transfer    | personal_transfer  | no                |
| business_sale      | personal_transfer    | personal_transfer  | yes -> review     |
| personal_transfer  | merchant_settlement  | unresolved         | no                |
| anything           | no single match      | unresolved         | no                |
| anything           | outside coverage     | unresolved         | no                |

Only `business_sale` rows reach Yash. Personal and unresolved rows stay in the
audit, which review.py reads.
"""
from __future__ import annotations

import pandas as pd

from .ingest import prepare_evidence, prepare_inflows

ACCEPTED_COLUMNS = ["tx_id", "vendor_id", "date", "amount", "source_type"]
AUDIT_COLUMNS = [
    "tx_id", "vendor_id", "date", "amount", "claimed_type", "evidence_type",
    "classification", "reason", "conflicting_claim",
]
_KEYS = ["vendor_id", "evidence_ref", "amount_satang"]


def _classify_row(claimed: str, evidence: str | None, within_coverage: bool) -> tuple[str, str, bool]:
    if not within_coverage:
        return "unresolved", "Dated outside the statement coverage period", False
    if evidence is None:
        return "unresolved", "No single source record matches this shop, reference and amount", False
    if evidence == "merchant_settlement":
        if claimed == "business_sale":
            return "business_sale", "Matched to a merchant settlement", False
        return "unresolved", "Shop described it as personal but the source shows a merchant settlement", False
    if evidence == "personal_transfer":
        if claimed == "business_sale":
            return "personal_transfer", "Claimed as a sale but the source record shows a personal transfer", True
        return "personal_transfer", "Personal transfer, excluded from business sales", False
    return "unresolved", f"Unrecognised source record type: {evidence}", False


def classify_receipts(raw_inflows, sale_evidence, roster=None, coverage=None):
    """Return `(accepted_sales, classification_audit)` as DataFrames.

    `accepted_sales` has one row per accepted sale: tx_id, vendor_id, date
    (ISO string), amount (THB) and source_type="business_sale".
    `classification_audit` has one row per inflow with its classification,
    a plain-English reason and the conflicting-claim flag.
    `roster` and `coverage` are optional extra checks (unknown vendors raise,
    out-of-coverage inflows become unresolved).
    """
    inflows = prepare_inflows(raw_inflows, roster=roster, coverage=coverage)
    evidence = prepare_evidence(sale_evidence)

    # A key with two different evidence types is ambiguous, so it matches nothing.
    types = evidence.groupby(_KEYS)["evidence_type"].agg(lambda s: s.iloc[0] if s.nunique() == 1 else None)
    matched = inflows.merge(types.rename("evidence_type").reset_index(), on=_KEYS, how="left")
    matched["evidence_type"] = matched["evidence_type"].astype(object).where(matched["evidence_type"].notna(), None)

    results = [
        _classify_row(claimed, evidence_type, bool(covered))
        for claimed, evidence_type, covered in zip(
            matched["claimed_type"], matched["evidence_type"], matched["within_coverage"])
    ]
    matched["classification"] = [result[0] for result in results]
    matched["reason"] = [result[1] for result in results]
    matched["conflicting_claim"] = [result[2] for result in results]

    audit = (matched.reindex(columns=AUDIT_COLUMNS)
             .sort_values(["vendor_id", "date", "tx_id"], kind="stable")
             .reset_index(drop=True))
    audit["conflicting_claim"] = audit["conflicting_claim"].astype(bool)

    accepted = audit.loc[audit["classification"] == "business_sale", ["tx_id", "vendor_id", "date", "amount"]].copy()
    accepted["source_type"] = "business_sale"
    return accepted[ACCEPTED_COLUMNS].reset_index(drop=True), audit


def audit_summary(classification_audit: pd.DataFrame) -> pd.DataFrame:
    """Per-shop counts for the lender screen. No transaction-level detail."""
    columns = ["vendor_id", "business_sales", "personal_transfers", "unresolved",
               "conflicting_claims", "excluded_thb"]
    if classification_audit.empty:
        return pd.DataFrame(columns=columns)
    audit = classification_audit
    excluded = audit["classification"] != "business_sale"
    summary = audit.assign(
        business_sales=audit["classification"].eq("business_sale"),
        personal_transfers=audit["classification"].eq("personal_transfer"),
        unresolved=audit["classification"].eq("unresolved"),
        conflicting_claims=audit["conflicting_claim"],
        excluded_thb=audit["amount"].where(excluded, 0.0),
    ).groupby("vendor_id", as_index=False)[columns[1:]].sum()
    for column in columns[1:5]:
        summary[column] = summary[column].astype(int)
    return summary[columns]
