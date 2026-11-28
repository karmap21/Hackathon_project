"""Deterministic fictional inputs. No external services or personal data."""
from dataclasses import dataclass
from datetime import timedelta
from math import exp
from random import Random

from .scenarios import SCENARIO_IDS, SCENARIOS, WINDOW_END, WINDOW_START


@dataclass
class Fixtures:
    roster: list[dict]
    raw_inflows: list[dict]
    sale_evidence: list[dict]
    asset_claims: list[dict]
    asset_evidence: list[dict]
    trade_summaries: list[dict]
    coverage: list[dict]
    applications: list[dict]
    training_labels: list[dict]
    scenario_ids: tuple[str, ...]


def load_fixtures(seed: int = 42) -> Fixtures:
    """Return fresh tables as lists of records, accepted by pandas.DataFrame."""
    rng = Random(seed)
    fixtures = Fixtures([], [], [], [], [], [], [], [], [], SCENARIO_IDS)

    def add_inflow(vendor_id, day, amount, claimed_type, source_channel, evidence_type):
        tx_id = f"{vendor_id}-{len(fixtures.raw_inflows) + 1:07d}"
        reference = f"E-{tx_id}"
        fields = dict(vendor_id=vendor_id, amount=amount, evidence_ref=reference)
        fixtures.raw_inflows.append(dict(
            **fields, tx_id=tx_id, date=day.isoformat(),
            claimed_type=claimed_type, source_channel=source_channel,
        ))
        fixtures.sale_evidence.append(dict(**fields, evidence_type=evidence_type))

    def add_vendor(vendor_id, name, stall_type, district, start, buyer_share=None):
        fixtures.roster.append(dict(
            vendor_id=vendor_id, store_name=name, stall_type=stall_type, district=district,
        ))
        period = (start.isoformat(), WINDOW_END.isoformat())
        fixtures.coverage.append(dict(
            vendor_id=vendor_id, coverage_start=period[0], coverage_end=period[1],
        ))
        fixtures.trade_summaries.append(dict(
            vendor_id=vendor_id, period_start=period[0], period_end=period[1],
            top_business_buyer_share=buyer_share,
        ))

    for vendor_id, name, stall_type, district in SCENARIOS:
        start = WINDOW_END - timedelta(days=13) if vendor_id == "S03" else WINDOW_START
        add_vendor(vendor_id, name, stall_type, district, start, 0.65 if vendor_id == "S02" else None)
        fixtures.applications.append(dict(
            vendor_id=vendor_id,
            purpose="New noodle cart" if vendor_id == "S01" else "Business working capital",
            requested_thb=12000 if vendor_id == "S01" else 10000,
            monthly_payment_budget_thb=0 if vendor_id == "S04" else 1500,
        ))
        for offset in range((WINDOW_END - start).days + 1):
            day = start + timedelta(days=offset)
            if vendor_id == "S06" and day.weekday() == 6:
                continue
            if vendor_id == "S05":
                amounts = [50] * 20
            elif vendor_id == "S02":
                amounts = [80] * (30 if (WINDOW_END - day).days < 14 else 10)
            elif vendor_id in ("S01", "S08"):
                amounts = [55, 65, 75, 85, 95, 105, 115, 125, 135, 145]
            else:
                amounts = [rng.randrange(25, 190) for _ in range(rng.randint(4, 16))]
            for amount in amounts:
                add_inflow(vendor_id, day, amount, "business_sale", "promptpay_qr", "merchant_settlement")
        if vendor_id == "S08":
            add_inflow(vendor_id, WINDOW_END, 2000, "personal_transfer", "mixed_account", "personal_transfer")
            add_inflow(vendor_id, WINDOW_END, 3000, "business_sale", "mixed_account", "personal_transfer")

    for asset_id, asset_type, claim, evidence_type in (
        ("A01", "Freezer", "owned", "ownership_document"),
        ("A02", "Oven", "leased", "lease_document"),
        ("A03", "Mixer", "owned", None),
    ):
        reference = f"ASSET-{asset_id}" if evidence_type else None
        fields = dict(vendor_id="S09", asset_id=asset_id, evidence_ref=reference)
        fixtures.asset_claims.append(dict(**fields, asset_type=asset_type, ownership_claim=claim))
        if evidence_type:
            fixtures.asset_evidence.append(dict(
                **fields, evidence_type=evidence_type, encumbrance_status="unknown",
            ))

    for number in range(1, 501):
        vendor_id = f"T{number:04d}"
        add_vendor(vendor_id, f"Sample shop {number:04d}", "Market shop", "Demo district", WINDOW_START)
        fixtures.applications.append(dict(
            vendor_id=vendor_id, purpose="Training example", requested_thb=10000,
            monthly_payment_budget_thb=0,
        ))
        active_probability = rng.uniform(0.4, 1)
        base = rng.randint(180, 1500)
        variability = rng.uniform(0.04, 0.60)
        trend = rng.uniform(-0.60, 0.65)
        days = (WINDOW_END - WINDOW_START).days + 1
        for offset in range(days):
            if rng.random() >= active_probability:
                continue
            day = WINDOW_START + timedelta(days=offset)
            amount = max(1, round(base * (1 + trend * offset / (days - 1) + rng.uniform(-variability, variability))))
            add_inflow(vendor_id, day, amount, "business_sale", "promptpay_qr", "merchant_settlement")
        log_odds = 1.6 - 2.6 * active_probability - base / 1800 + 1.7 * variability - 1.3 * trend
        probability = 1 / (1 + exp(-log_odds))
        fixtures.training_labels.append(dict(vendor_id=vendor_id, defaulted=int(rng.random() < probability)))

    return fixtures


def river_inputs(fixtures: Fixtures, variant: str = "mixed") -> tuple[list[dict], list[dict]]:
    """Return S08 alone for paired tests without changing sale IDs or coverage."""
    excluded_amounts = {
        "clean": {2000, 3000},
        "ordinary_transfer": {3000},
        "mixed": set(),
    }
    if variant not in excluded_amounts:
        raise ValueError(f"Unknown River tea shop variant: {variant}")
    rows = [
        row.copy() for row in fixtures.raw_inflows
        if row["vendor_id"] == "S08" and not (
            row["source_channel"] == "mixed_account"
            and row["amount"] in excluded_amounts[variant]
        )
    ]
    refs = {row["evidence_ref"] for row in rows}
    evidence = [row.copy() for row in fixtures.sale_evidence if row["evidence_ref"] in refs]
    return rows, evidence
