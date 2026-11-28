"""UI-only stand-in for `src.pipeline.load_demo` and `src.export.export_profile`.

MASTER.md: "Adi can start with a tiny DemoData fixture matching this contract
while the other branches are underway." Nothing here is the team's scoring or
policy; the numbers are placeholders shaped like the contract so every screen
state can be designed. The app switches to the real pipeline automatically
once `src/pipeline.py` exists.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
import pandas as pd

AS_OF = "2026-10-31"
WINDOW_START = date(2026, 5, 1)
WINDOW_END = date(2026, 10, 31)
SOURCE = "Synthetic PromptPay QR merchant settlements (UI sample)"


@dataclass
class DemoData:
    roster: pd.DataFrame
    daily: pd.DataFrame
    assessments: pd.DataFrame
    portfolio: dict
    collateral: pd.DataFrame


ROSTER = [
    ("S01", "Somchai’s noodle stall", "Noodles", "Bang Rak"),
    ("S02", "Mali’s flower shop", "Flowers", "Phra Nakhon"),
    ("S03", "Noi’s juice kiosk", "Juice", "Pathum Wan"),
    ("S04", "Lek’s repair shop", "Repairs", "Dusit"),
    ("S05", "Pim’s fixed-price rice stall", "Rice", "Chatuchak"),
    ("S06", "Dao’s market bakery", "Bakery", "Din Daeng"),
    ("S08", "River tea shop", "Tea", "Khlong San"),
    ("S09", "Market catering stall", "Catering", "Huai Khwang"),
]


def _daily(rng: np.random.Generator, vid: str) -> list[dict]:
    rows = []
    start = WINDOW_END - timedelta(days=13) if vid == "S03" else WINDOW_START
    d = WINDOW_START
    base = {"S01": 880, "S02": 1100, "S03": 620, "S04": 1500, "S05": 950,
            "S06": 1250, "S08": 780, "S09": 2100}[vid]
    i = 0
    while d <= WINDOW_END:
        covered = d >= start
        amt = 0.0
        if covered:
            if vid == "S04":
                amt = max(0, rng.normal(base, base * 0.55))
            elif vid == "S06" and d.weekday() == 0:
                amt = 0.0  # weekly closure: covered zero
            elif vid == "S05":
                amt = 50 * int(rng.normal(19, 3))
            else:
                amt = max(0, rng.normal(base, base * 0.18))
                if vid == "S01" and rng.random() < 0.07:
                    amt = 0.0
            if vid == "S02" and d > WINDOW_END - timedelta(days=14):
                amt *= 2.4
        rows.append(dict(vendor_id=vid, date=d.isoformat(),
                         gross_receipts_thb=round(amt, 2) if covered else None, covered=covered))
        d += timedelta(days=1)
        i += 1
    return rows


def _pay(p: float, rate: float, n: int = 12) -> float:
    r = rate / 12
    return round(p * r / (1 - (1 + r) ** -n), 2)


def load_demo(seed: int = 42, as_of: str = AS_OF) -> DemoData:
    rng = np.random.default_rng(seed)
    roster = pd.DataFrame(ROSTER, columns=["vendor_id", "store_name", "stall_type", "district"])
    daily = pd.DataFrame([r for vid, *_ in ROSTER for r in _daily(rng, vid)])

    def row(vid, status, score, band, pd_, principal, rate, purpose, requested, budget,
            reasons, review_reasons=(), next_step="", top_share=None, surge=None):
        cov = daily[(daily.vendor_id == vid) & daily.covered]
        payment = _pay(principal, rate) if principal else None
        return dict(
            vendor_id=vid, as_of=as_of,
            coverage_start=cov.date.min(), coverage_end=cov.date.max(),
            observed_gross_receipts_thb=round(float(cov.gross_receipts_thb.sum()), 2),
            source_label=SOURCE, status=status, score=score, band=band, pd_demo=pd_,
            reasons=list(reasons), review_required=status == "manual_review",
            review_reasons=list(review_reasons), top_business_buyer_share=top_share,
            final14_to_baseline_ratio=surge,
            purpose=purpose, requested_thb=requested, monthly_payment_budget_thb=budget,
            principal_thb=principal, annual_rate=rate if principal else None,
            term_months=12 if principal else None, payment_thb=payment,
            expected_loss_thb=round(pd_ * principal * 0.5, 2) if principal else None,
            next_step=next_step,
        )

    a = [
        row("S01", "illustrative_offer", 781, "A", 0.125, 12000.0, 0.12, "New noodle cart", 12000, 1500,
            ["Sales on 27 of the last 30 covered days helped your assessment.",
             "Daily receipts stayed close to your average of ฿872 across 184 covered days (May–Oct 2026).",
             "Receipts held steady month to month, with no downward trend."],
            next_step="Share this profile with a lender to discuss the cart."),
        row("S02", "manual_review", 712, "B", 0.21, None, 0.15, "Business working capital", 10000, 1500,
            ["Average daily receipts of ฿1,240 across 184 covered days."],
            ["Largest business buyer accounted for 65% of sales (1 May – 31 Oct 2026).",
             "Mean receipts in the final 14 days were 2.4× the earlier covered-day mean."],
            next_step="A reviewer will ask you about the recent jump in wholesale orders. "
                      "You can add a short explanation and any supporting invoices.",
            top_share=0.65, surge=2.4),
        row("S03", "insufficient_history", None, None, None, None, None, "Business working capital", 10000, 1500,
            [], next_step="Add statements from before 18 October 2026, or come back after 90 covered days."),
        row("S04", "no_offer", 664, "B", 0.24, None, None, "Business working capital", 10000, 0,
            ["Sales on 25 of the last 30 covered days helped your assessment.",
             "Daily receipts varied widely (±55% around the mean), which lowered the score."],
            next_step="Your existing business repayments use the whole monthly budget you entered. "
                      "Once one finishes, run the assessment again."),
        row("S05", "illustrative_offer", 702, "B", 0.19, 10000.0, 0.15, "Business working capital", 10000, 1500,
            ["Sales on 30 of the last 30 covered days helped your assessment.",
             "Steady receipts of about ฿950 a day across 184 covered days.",
             "Fixed ฿50 portions are normal for your menu and did not affect the result."],
            next_step="Share this profile with a lender to discuss working capital."),
        row("S06", "illustrative_offer", 731, "B", 0.16, 10000.0, 0.15, "Business working capital", 10000, 1500,
            ["Your weekly Monday closure is counted as a zero-sales day, not as missing history.",
             "Sales on 26 of the last 30 covered days helped your assessment.",
             "Average daily receipts of ฿1,071 across 184 covered days."],
            next_step="Share this profile with a lender to discuss working capital."),
        row("S08", "manual_review", 744, "B", 0.15, None, 0.15, "Business working capital", 10000, 1500,
            ["Sales on 28 of the last 30 covered days helped your assessment.",
             "Two personal transfers were excluded and did not change the score."],
            ["One transfer claimed as a sale conflicts with its source record (ref E-S08-0000412)."],
            next_step="A reviewer will check one payment marked as a sale. "
                      "You can explain it or remove the claim."),
        row("S09", "illustrative_offer", 768, "A", 0.13, 10000.0, 0.12, "Business working capital", 10000, 1500,
            ["Sales on 29 of the last 30 covered days helped your assessment.",
             "Average daily receipts of ฿2,096 across 184 covered days."],
            next_step="Share this profile with a lender to discuss working capital."),
    ]
    assessments = pd.DataFrame(a)
    offers = assessments[assessments.status == "illustrative_offer"]
    portfolio = dict(
        counts=assessments.status.value_counts().to_dict(),
        total_principal_thb=round(float(offers.principal_thb.sum()), 2),
        expected_loss_thb=round(float(offers.expected_loss_thb.sum()), 2),
        loss_given_default=0.5,
    )
    collateral = pd.DataFrame([
        dict(vendor_id="S09", asset_id="A-S09-1", asset_type="Chest freezer", ownership_claim="owned",
             evidence_ref="Purchase receipt INV-2291", verification_status="supported_owned",
             encumbrance_status="unknown"),
        dict(vendor_id="S09", asset_id="A-S09-2", asset_type="Commercial oven", ownership_claim="owned",
             evidence_ref="Rental agreement RA-118", verification_status="leased_or_third_party",
             encumbrance_status="unknown"),
        dict(vendor_id="S09", asset_id="A-S09-3", asset_type="Food warmer", ownership_claim="owned",
             evidence_ref="None supplied", verification_status="unverified", encumbrance_status="unknown"),
    ])
    return DemoData(roster, daily, assessments, portfolio, collateral)


def export_profile(assessment: dict) -> bytes:
    a = assessment
    lines = [
        "VENDORCREDIT · PORTABLE BUSINESS PROFILE",
        "SYNTHETIC DEMO DATA. Not a real business or a real credit decision.",
        "",
        f"Business:        {a['store_name']}",
        f"As of:           {a['as_of']}",
        f"Covered dates:   {a['coverage_start']} to {a['coverage_end']}",
        f"Source:          {a['source_label']}",
        f"Observed gross receipts: THB {a['observed_gross_receipts_thb']:,.2f}",
        "",
        f"Score:           {a['score'] if a['score'] is not None else 'Not scored'}"
        + (f" (band {a['band']})" if a.get("band") else ""),
        f"Status:          {a['status'].replace('_', ' ')}",
        "",
        "Reasons:",
        *[f"  - {r}" for r in (a.get("reasons") or ["None (not enough covered history)"])],
    ]
    if a.get("principal_thb"):
        lines += ["", "Illustrative terms:",
                  f"  Principal THB {a['principal_thb']:,.2f} · {a['term_months']} months · "
                  f"{a['annual_rate']:.0%} nominal a year, no fees",
                  f"  Monthly payment THB {a['payment_thb']:,.2f} "
                  f"(assumed budget THB {a['monthly_payment_budget_thb']:,.2f})"]
    lines += ["", f"Next step: {a['next_step']}", "",
              "Limits: QR receipts show only part of a cash business. Gross receipts omit costs",
              "and existing debt. No payer-level records are included in this file."]
    return ("\n".join(lines) + "\n").encode("utf-8")
