"""Turn a score into an illustrative loan offer or a clear next step.

Owner: Rishabh. Every amount and rate here is an illustrative design
assumption, not an advertised Thai lending product.

Status order (first match wins):
1. insufficient_history: no score, fewer than 90 covered days, no positive
   receipts or no wholly covered month.
2. manual_review: review.py referred the shop.
3. no_offer: band D, nothing left in the budget after existing loans, or a
   refinance the offer cannot fully pay off.
4. illustrative_offer.

Bands: A >= 750 (12%, cap 1.00x), B >= 650 (15%, 0.75x), C >= 550 (18%,
0.50x), D below 550. The cap multiplies **low-season** monthly receipts so the
payment stays affordable in the quietest month. 12-month amortising loan, no
fees. Principal = min(request, band cap, what the available budget affords).
Expected loss = PD x principal x 50% LGD.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

import pandas as pd

DEFAULT_POLICY = dict(
    version="demo-2026-11-28",
    term_months=12,
    loss_given_default=0.50,
    min_covered_days=90,
    bands=(  # (band, minimum score, nominal annual rate, cap x low-season monthly receipts)
        ("A", 750, 0.12, 1.00),
        ("B", 650, 0.15, 0.75),
        ("C", 550, 0.18, 0.50),
    ),
)

ASSESSMENT_COLUMNS = [
    "vendor_id", "status", "band", "score", "pd_demo", "principal_thb", "annual_rate", "term_months",
    "payment_thb", "expected_loss_thb", "next_step", "decision_reasons",
    "requested_thb", "monthly_payment_budget_thb", "existing_repayments_thb", "released_repayment_thb",
    "available_budget_thb", "affordable_principal_thb", "band_cap_thb", "monthly_receipts_thb",
    "low_season_monthly_receipts_thb", "refinance_liability_id", "refinanced_payment_thb",
    "monthly_saving_thb", "debt_service_ratio", "bills_counted", "bills_on_time_share", "policy_version",
]


def money(value) -> float:
    """Round THB to the satang, half up, so displayed payments match hand calculations."""
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def band_for(score, policy=DEFAULT_POLICY):
    """Return (band, annual_rate, cap_multiple). Band D has no rate or cap."""
    for band, minimum, rate, cap in policy["bands"]:
        if score >= minimum:
            return band, rate, cap
    return "D", None, None


def monthly_payment(principal: float, annual_rate: float, term_months: int) -> float:
    """Level monthly payment on an amortising loan."""
    if principal <= 0:
        return 0.0
    r = annual_rate / 12
    if r == 0:
        return principal / term_months
    return principal * r / (1 - (1 + r) ** (-term_months))


def affordable_principal(budget: float, annual_rate: float, term_months: int) -> float:
    """The largest principal whose monthly payment fits the budget."""
    if budget <= 0:
        return 0.0
    r = annual_rate / 12
    if r == 0:
        return budget * term_months
    return budget * (1 - (1 + r) ** (-term_months)) / r


def _frame(table, columns=("vendor_id",)) -> pd.DataFrame:
    if table is None:
        return pd.DataFrame(columns=list(columns))
    frame = table.copy() if isinstance(table, pd.DataFrame) else pd.DataFrame(list(table))
    return frame if not frame.empty else pd.DataFrame(columns=list(columns))


def _missing(value) -> bool:
    return value is None or (isinstance(value, float) and pd.isna(value))


def _index(table, columns) -> dict:
    frame = _frame(table, columns)
    return {row["vendor_id"]: row for row in frame.to_dict(orient="records")}


def _thb(value) -> str:
    return f"฿{value:,.2f}" if value % 1 else f"฿{value:,.0f}"


def assess_offers(features, scores, reviews, obligations, seasonal, applications, policy=None) -> pd.DataFrame:
    """One assessment row per application. See the module docstring for the rules.

    `features` may be None until Yash's features.py lands. When present, a row
    with `history_sufficient = False` is treated as insufficient history.
    """
    policy = policy or DEFAULT_POLICY
    term = policy["term_months"]
    feature_rows = _index(features, ("vendor_id", "history_sufficient"))
    score_rows = _index(scores, ("vendor_id", "score", "pd_demo"))
    review_rows = _index(reviews, ("vendor_id", "review_required", "review_reasons"))
    obligation_rows = _index(obligations, ("vendor_id",))
    seasonal_rows = _index(seasonal, ("vendor_id",))

    rows = []
    for application in _frame(applications).to_dict(orient="records"):
        vendor_id = application["vendor_id"]
        feature = feature_rows.get(vendor_id, {})
        scored = score_rows.get(vendor_id, {})
        review = review_rows.get(vendor_id, {})
        owed = obligation_rows.get(vendor_id, {})
        season = seasonal_rows.get(vendor_id, {})

        score = scored.get("score")
        score = None if _missing(score) else int(score)
        pd_demo = scored.get("pd_demo")
        pd_demo = None if _missing(pd_demo) else float(pd_demo)
        budget = float(application.get("monthly_payment_budget_thb") or 0)
        existing = float(owed.get("existing_repayments_thb") or 0)
        monthly = season.get("monthly_receipts_thb")
        low_season = season.get("low_season_monthly_receipts_thb")
        covered_days = int(season.get("covered_days") or 0)

        refinance_id = application.get("refinance_liability_id")
        refinance_id = None if _missing(refinance_id) else refinance_id
        refinanced = next((loan for loan in owed.get("liabilities", []) or []
                           if loan["liability_id"] == refinance_id), None)
        released = float(refinanced["monthly_repayment_thb"]) if refinanced else 0.0
        requested = float(refinanced["outstanding_thb"]) if refinanced else float(application.get("requested_thb") or 0)
        available = max(0.0, budget - existing + released)

        row = dict(
            vendor_id=vendor_id, status=None, band=None, score=score, pd_demo=pd_demo,
            principal_thb=None, annual_rate=None, term_months=None, payment_thb=None,
            expected_loss_thb=None, next_step=None, decision_reasons=[],
            requested_thb=money(requested), monthly_payment_budget_thb=money(budget),
            existing_repayments_thb=money(existing), released_repayment_thb=money(released),
            available_budget_thb=money(available), affordable_principal_thb=None, band_cap_thb=None,
            monthly_receipts_thb=monthly, low_season_monthly_receipts_thb=low_season,
            refinance_liability_id=refinance_id, refinanced_payment_thb=money(released) if refinanced else None,
            monthly_saving_thb=None,
            debt_service_ratio=round(existing / monthly, 4) if monthly else None,
            bills_counted=owed.get("bills_counted"), bills_on_time_share=owed.get("bills_on_time_share"),
            policy_version=policy["version"],
        )
        reasons = row["decision_reasons"]

        # 1. Insufficient history
        short = (score is None or feature.get("history_sufficient") is False
                 or covered_days < policy["min_covered_days"] or not monthly or _missing(low_season))
        if short:
            row["status"] = "insufficient_history"
            reasons.append(f"{covered_days} covered days of statements; at least {policy['min_covered_days']} are needed")
            row["next_step"] = ("Add earlier statements or merchant records so we can see at least "
                                f"{policy['min_covered_days']} days of sales.")
            rows.append(row)
            continue

        row["band"], rate, cap_multiple = band_for(score, policy)

        # 2. Manual review
        if review.get("review_required"):
            row["status"] = "manual_review"
            reasons.extend(review.get("review_reasons") or [])
            row["next_step"] = ("A reviewer will look at the flagged activity before any offer. "
                                "You can explain it or provide supporting records.")
            rows.append(row)
            continue

        # 3. No offer
        if row["band"] == "D":
            row["status"] = "no_offer"
            reasons.append(f"Score {score} is below the {policy['bands'][-1][1]} needed for an automatic offer")
            row["next_step"] = "Keep trading through QR payments. More regular sales days will help your next assessment."
            rows.append(row)
            continue
        if available <= 0:
            row["status"] = "no_offer"
            reasons.append(f"Existing business repayments of {_thb(existing)}/month use the whole "
                           f"{_thb(budget)}/month budget")
            row["next_step"] = "Apply again once existing business loan repayments go down."
            rows.append(row)
            continue

        cap = low_season * cap_multiple
        affordable = affordable_principal(available, rate, term)
        principal = money(min(requested, cap, affordable))
        row.update(band_cap_thb=money(cap), affordable_principal_thb=money(affordable))
        if refinanced and principal < money(requested):
            row["status"] = "no_offer"
            reasons.append(f"The most we could offer, {_thb(principal)}, would not clear the "
                           f"{_thb(requested)} balance being refinanced")
            row["next_step"] = "Ask about a partial refinance with a reviewer, or apply again after paying the balance down."
            rows.append(row)
            continue

        # 4. Illustrative offer
        payment = money(monthly_payment(principal, rate, term))
        limit = min((("request", requested), ("band cap", cap), ("budget", affordable)), key=lambda item: item[1])[0]
        row.update(
            status="illustrative_offer", principal_thb=principal, annual_rate=rate, term_months=term,
            payment_thb=payment, expected_loss_thb=money(pd_demo * principal * policy["loss_given_default"])
            if pd_demo is not None else None,
        )
        reasons.append(f"Band {row['band']} at {rate:.0%} a year over {term} months; the amount is limited by the {limit}")
        if refinanced:
            row["monthly_saving_thb"] = money(released - payment)
            lender = {"informal": "an informal", "bank": "a bank", "non_bank": "a non-bank"}.get(
                refinanced["lender_type"], "an existing")
            reasons.append(f"Replaces {lender} loan costing {_thb(released)}/month "
                           f"with {_thb(payment)}/month")
        row["next_step"] = "Download your profile and share it with a lender of your choice. Terms are illustrative."
        rows.append(row)
    return pd.DataFrame(rows, columns=ASSESSMENT_COLUMNS)


def summarise_portfolio(assessments, vendor_ids=None) -> dict:
    """Counts by status plus offered principal and expected loss.

    Pass `vendor_ids` (e.g. the demo scenario IDs) so the 500 training shops
    stay out of the lender's portfolio. Only illustrative offers add exposure.
    """
    frame = _frame(assessments, ("vendor_id", "status", "principal_thb", "expected_loss_thb"))
    if vendor_ids is not None:
        frame = frame[frame["vendor_id"].isin(list(vendor_ids))]
    offers = frame[frame["status"] == "illustrative_offer"]
    counts = frame["status"].value_counts().to_dict()
    return dict(
        applicants=int(len(frame)),
        counts_by_status={status: int(counts.get(status, 0)) for status in
                          ("illustrative_offer", "manual_review", "no_offer", "insufficient_history")},
        offers=int(len(offers)),
        total_principal_thb=money(offers["principal_thb"].fillna(0).sum()),
        expected_loss_thb=money(offers["expected_loss_thb"].fillna(0).sum()),
    )
