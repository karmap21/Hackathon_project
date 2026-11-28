"""VendorCredit points scorecard: score, demo PD and plain-language reasons.

Owner: Yash.

How a score is made
-------------------
1. Each factor becomes 0-100 points on a straight ruler between a "worst" and a "best" value:
       points = 100 * (value - worst) / (best - worst), capped to 0..100
2. Factors and weights (fixed judgement calls, not learned from data):
       regularity  50%  average of
                          - period_coverage:  share of the shop's own cycles with income (0% -> 0, 100% -> 100)
                          - period_variation: how much cycle totals vary (100% -> 0, 0% -> 100)
       bills       30%  punctuality of the shop's verified bills from Adi's app (features.summarise_bills): on time
                          = full credit, 1-29 days late = half, 30+ days late or unpaid = none, last
                          3 months count double (0 -> 0, 1 -> 100). Needs at least MIN_BILLS bills.
       history     20%  covered days of records (90 -> 0, 365 -> 100)
   A factor that cannot be measured (e.g. no bills) is dropped and the others are scaled up so
   the weights still add to 1. It is never counted as zero.
3. total (0-100) = weighted average of the factor points
4. score = round(300 + 5.5 * total)            -> 300..850, bands A/B/C/D are applied in policy.py
   pd_demo = 1 - total / 100                   -> so score == round(850 - 550 * pd_demo), as in MASTER.md

Income level and income trend are deliberately not scored: the score says how reliable a shop is,
and policy.py's affordability check decides how much it can borrow.

Rows without sufficient history get null score and PD and an empty reasons list.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .features import BILL_COLUMNS, summarise_bills

DATA_LABEL = ("Synthetic data. Demo scorecard with fixed, judgement-based weights; "
              "not an NCB credit score and not validated on real repayments.")
SCORECARD_VERSION = "points-v1"
MIN_BILLS = 3
MAX_REASONS = 3
DEMO_ID_PATTERN = re.compile(r"^S\d{2}$")  # named demo cases never enter evaluation

SCORE_COLUMNS = ["vendor_id", "pd_demo", "score", "reasons", "regularity_points", "bills_points",
                 "history_points", "total_points", "weights_used", "scorecard_version"]


@dataclass(frozen=True)
class Scorecard:
    weights: dict = field(default_factory=lambda: {"regularity": 0.5, "bills": 0.3, "history": 0.2})
    # (worst, best) anchors for each measurement
    coverage_anchor: tuple = (0.0, 1.0)
    variation_anchor: tuple = (1.0, 0.0)
    bills_anchor: tuple = (0.0, 1.0)
    history_anchor: tuple = (90, 365)
    floor: int = 300
    ceiling: int = 850


DEFAULT_SCORECARD = Scorecard()


def _missing(value) -> bool:
    return value is None or (isinstance(value, float) and math.isnan(value)) or value is pd.NA


def linear_points(value, worst, best) -> float:
    """Place value on a ruler from worst (0 points) to best (100 points). NaN stays NaN."""
    if _missing(value):
        return float("nan")
    points = 100.0 * (float(value) - worst) / (best - worst)
    return float(min(100.0, max(0.0, points)))


def combine(points: dict, weights: dict) -> tuple[float, dict]:
    """Weighted average of the measurable factors. Returns (total 0-100, weights actually used)."""
    usable = {k: w for k, w in weights.items() if not _missing(points.get(k))}
    if not usable:
        return float("nan"), {}
    scale = sum(usable.values())
    used = {k: w / scale for k, w in usable.items()}
    return sum(points[k] * w for k, w in used.items()), used


def score_from_total(total: float, card: Scorecard = DEFAULT_SCORECARD) -> tuple[int, float]:
    """(score, pd_demo) from a 0-100 total. Rounds half up."""
    span = card.ceiling - card.floor
    score = int(math.floor(card.floor + span * total / 100.0 + 0.5))
    return score, 1.0 - total / 100.0


def factor_points(row, card: Scorecard = DEFAULT_SCORECARD) -> dict:
    coverage = linear_points(row.get("period_coverage"), *card.coverage_anchor)
    variation = linear_points(row.get("period_variation"), *card.variation_anchor)
    parts = [p for p in (coverage, variation) if not math.isnan(p)]
    counted = row.get("bills_counted")
    enough_bills = not _missing(counted) and counted >= MIN_BILLS
    return {
        "regularity": sum(parts) / len(parts) if parts else float("nan"),
        "bills": linear_points(row.get("bills_on_time_score"), *card.bills_anchor) if enough_bills else float("nan"),
        "history": linear_points(row.get("covered_days"), *card.history_anchor),
    }


# ---------------------------------------------------------------- reasons

def _day(d) -> str:
    return f"{d.day} {d:%b %Y}"


HELPED_AT = 75  # factor points at or above this read as "helped your score"


def _period(row, start="covered_start", end="covered_end") -> str:
    return f"{_day(row[start])} to {_day(row[end])}"


STREAM_LABELS = {"business_sale": "sales", "wage_income": "verified wages", "harvest_payment": "harvest payments"}


def _stream_clause(p) -> str:
    """One income stream on its own cycle, e.g. 'sales in 34 of 38 full weeks (varied 69%)'."""
    label = STREAM_LABELS.get(p["stream"], p["stream"].replace("_", " "))
    var = p.get("period_variation")
    var_text = "" if _missing(var) else f" (varied {var:.0%})"
    if p.get("cycle") == "payment":
        return (f"{label}: {int(p['periods_with_income'])} of {int(p['payments_expected'])} expected payments, "
                f"about every {p['typical_gap_days']:.0f} days{var_text}")
    if p.get("cycle") in ("weekly", "monthly"):
        unit = "weeks" if p["cycle"] == "weekly" else "months"
        return f"{label} in {int(p['periods_with_income'])} of {int(p['cycles_observed'])} full {unit}{var_text}"
    return f"{label}: too few payments to measure"


def _regularity_reason(row, points: float) -> str:
    verb = "helped your score" if points >= HELPED_AT else "held your score back"
    if row.get("cycle") == "mixed":
        clauses = [_stream_clause(p) for p in row["income_streams"][:3]]
        text = "; ".join(clauses)
        return (f"Each income stream was judged on its own cycle: {text[0].upper()}{text[1:]} "
                f"({_period(row, 'periods_start', 'periods_end')}). This {verb}.")
    var = row["period_variation"]
    var_text = "" if _missing(var) else f", and totals varied by {var:.0%} from one to the next"
    if row["cycle"] == "payment":
        return (f"{int(row['periods_with_income'])} of {int(row['payments_expected'])} expected payments arrived, "
                f"about every {row['typical_gap_days']:.0f} days ({_period(row)}){var_text}. This {verb}.")
    unit = "weeks" if row["cycle"] == "weekly" else "months"
    return (f"Income came in during {int(row['periods_with_income'])} of {int(row['cycles_observed'])} full {unit} "
            f"({_period(row, 'periods_start', 'periods_end')}){var_text}. This {verb}.")


def _bills_reason(row, points: float) -> str:
    counted = row.get("bills_counted")
    if _missing(counted) or counted == 0:
        return "No shop bills were supplied, so the score uses income regularity and history only."
    if counted < MIN_BILLS:
        return (f"Only {int(counted)} shop bill(s) were supplied, fewer than the {MIN_BILLS} needed, "
                f"so bills were left out of the score.")
    verb = "helped your score" if points >= HELPED_AT else "held your score back"
    period = row.get("bills_period")
    when = f" ({period})" if isinstance(period, str) else ""
    late = []
    if row.get("bills_late_minor"):
        late.append(f"{int(row['bills_late_minor'])} under 30 days late")
    if row.get("bills_late_major"):
        late.append(f"{int(row['bills_late_major'])} 30+ days late or unpaid")
    late_text = f", {' and '.join(late)}" if late else ""
    return (f"{int(row['bills_on_time'])} of {int(counted)} verified shop bills were paid by the due date"
            f"{late_text}{when}. This {verb}.")


def _history_reason(row, points: float) -> str:
    days = int(row["covered_days"])
    if points >= HELPED_AT:
        return f"{days} days of records ({_period(row)}) helped your score."
    return (f"{days} days of records so far ({_period(row)}). "
            f"A longer record, up to a year, would raise your score.")


def explain(row, points: dict) -> list[str]:
    reasons = [_regularity_reason(row, points["regularity"]),
               _bills_reason(row, points["bills"]),
               _history_reason(row, points["history"])]
    return reasons[:MAX_REASONS]


# ---------------------------------------------------------------- public interface

def _with_bills(features, bills) -> pd.DataFrame:
    frame = features.copy() if isinstance(features, pd.DataFrame) else pd.DataFrame(list(features))
    cols = [c for c in BILL_COLUMNS if c != "vendor_id"]
    frame = frame.drop(columns=[c for c in cols if c in frame.columns])
    if bills is None or frame.empty:
        return frame.assign(**{c: None for c in cols})
    windows = frame[["window_start", "window_end"]].drop_duplicates()
    summaries = [
        summarise_bills(bills, end, window_start=start).assign(window_start=start, window_end=end)
        for start, end in windows.itertuples(index=False, name=None)
    ]
    return frame.merge(pd.concat(summaries, ignore_index=True), on=["vendor_id", "window_start", "window_end"],
                       how="left", validate="many_to_one")


def score_vendors(model: Scorecard | None, features, bills=None) -> pd.DataFrame:
    """One row per vendor_id: vendor_id, pd_demo, score, reasons (+ points breakdown).

    `features` is built from Rishabh's accepted business transactions. `bills` is Adi's
    views/verify.bill_rows() output (due and paid dates per bill); punctuality is judged by
    features.summarise_bills(). Pass None and bills are treated as not supplied.
    """
    card = model or DEFAULT_SCORECARD
    frame = _with_bills(features, bills)
    out = []
    for _, row in frame.iterrows():
        sufficient = row.get("history_sufficient")
        if _missing(sufficient) or not bool(sufficient):
            out.append(dict(vendor_id=row["vendor_id"], pd_demo=None, score=None, reasons=[],
                            regularity_points=None, bills_points=None, history_points=None,
                            total_points=None, weights_used={}, scorecard_version=SCORECARD_VERSION))
            continue
        points = factor_points(row, card)
        total, used = combine(points, card.weights)
        score, pd_demo = score_from_total(total, card)
        out.append(dict(
            vendor_id=row["vendor_id"], pd_demo=pd_demo, score=score, reasons=explain(row, points),
            regularity_points=points["regularity"],
            bills_points=None if math.isnan(points["bills"]) else points["bills"],
            history_points=points["history"], total_points=total, weights_used=used,
            scorecard_version=SCORECARD_VERSION))
    scores = pd.DataFrame(out, columns=SCORE_COLUMNS)
    scores["score"] = scores["score"].astype("Int64")
    scores["pd_demo"] = scores["pd_demo"].astype(float)
    return scores


def _auc(labels: np.ndarray, risk: np.ndarray) -> float:
    """Area under the ROC curve via average ranks (no scikit-learn needed)."""
    pos, neg = labels.sum(), len(labels) - labels.sum()
    if pos == 0 or neg == 0:
        return float("nan")
    ranks = pd.Series(risk).rank(method="average").to_numpy()
    return float((ranks[labels == 1].sum() - pos * (pos + 1) / 2) / (pos * neg))


def train_model(features, labels, seed: int = 42, bills=None, exclude_ids=None):
    """Keep MASTER.md's interface. The scorecard has fixed weights, so nothing is fitted.

    Returns (scorecard, metrics). Metrics report how well the fixed weights rank the
    synthetic default labels on the training population (named S-cases excluded).
    """
    card = DEFAULT_SCORECARD
    labels = labels.copy() if isinstance(labels, pd.DataFrame) else pd.DataFrame(list(labels))
    scores = score_vendors(card, features, bills).merge(labels[["vendor_id", "defaulted"]], on="vendor_id")
    exclude = set(exclude_ids or [])
    keep = ~scores["vendor_id"].astype(str).str.match(DEMO_ID_PATTERN) & ~scores["vendor_id"].isin(exclude)
    scored = scores[keep & scores["pd_demo"].notna()]
    y = scored["defaulted"].astype(int).to_numpy()
    metrics = dict(
        seed=seed, method="fixed-weight points scorecard (no fitting)", scorecard_version=SCORECARD_VERSION,
        weights=dict(card.weights), n_evaluated=int(len(scored)), defaults=int(y.sum()),
        n_unscorable=int((keep & scores["pd_demo"].isna()).sum()),
        auc_vs_synthetic_labels=_auc(y, scored["pd_demo"].to_numpy()),
        data_label=DATA_LABEL)
    return card, metrics
