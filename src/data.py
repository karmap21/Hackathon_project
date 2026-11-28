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
    business_bills: list[dict]
    business_liabilities: list[dict]
    training_labels: list[dict]
    scenario_ids: tuple[str, ...]


def load_fixtures(seed: int = 42) -> Fixtures:
    """Return fresh tables as lists of records, accepted by pandas.DataFrame."""
    rng = Random(seed)
    fixtures = Fixtures(
        roster=[], raw_inflows=[], sale_evidence=[], asset_claims=[],
        asset_evidence=[], trade_summaries=[], coverage=[], applications=[],
        business_bills=[], business_liabilities=[], training_labels=[],
        scenario_ids=SCENARIO_IDS,
    )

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
            purpose={
                "S01": "New noodle cart", "S10": "Refinance existing business loan",
            }.get(vendor_id, "Business working capital"),
            requested_thb=12000 if vendor_id == "S01" else 10000,
            monthly_payment_budget_thb=1500,
            refinance_liability_id="L-S10-01" if vendor_id == "S10" else None,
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
            elif vendor_id == "S10":
                rainy_season_index = {5: 1.0, 6: 0.95, 7: 0.9, 8: 0.85, 9: 0.8, 10: 0.85}
                amounts = [round(amount * rainy_season_index[day.month])
                           for amount in (70, 80, 90, 100, 110, 120, 130, 140, 150, 160)]
            else:
                amounts = [rng.randrange(25, 190) for _ in range(rng.randint(4, 16))]
            for amount in amounts:
                add_inflow(vendor_id, day, amount, "business_sale", "promptpay_qr", "merchant_settlement")
        if vendor_id == "S08":
            add_inflow(vendor_id, WINDOW_END, 2000, "personal_transfer", "mixed_account", "personal_transfer")
            add_inflow(vendor_id, WINDOW_END, 3000, "business_sale", "mixed_account", "personal_transfer")

    for asset_id, asset_type, claim, evidence_type, purchase_price, age_years in (
        ("A01", "Freezer", "owned", "ownership_document", 24000, 2),
        ("A02", "Oven", "leased", "lease_document", 18000, 3),
        ("A03", "Mixer", "owned", None, 8000, 1),
    ):
        reference = f"ASSET-{asset_id}" if evidence_type else None
        fields = dict(vendor_id="S09", asset_id=asset_id, evidence_ref=reference)
        fixtures.asset_claims.append(dict(
            **fields, asset_type=asset_type, ownership_claim=claim,
            purchase_price_thb=purchase_price, age_years=age_years,
        ))
        if evidence_type:
            fixtures.asset_evidence.append(dict(
                **fields, evidence_type=evidence_type, encumbrance_status="unknown",
            ))

    for month in range(5, 11):
        fixtures.business_bills.append(dict(
            vendor_id="S06", bill_id=f"B-S06-{month:02d}", bill_type="electricity",
            period=f"2026-{month:02d}", due_date=f"2026-{month:02d}-20",
            paid_date=f"2026-{month:02d}-{24 if month in (7, 9) else 18}",
            amount_thb=950, payee="MEA", account_matches_shop=True, evidence_ref=f"BILL-E-{month:02d}",
        ))
    fixtures.business_bills.append(dict(
        vendor_id="S06", bill_id="B-S06-WATER", bill_type="water", period="2026-10",
        due_date="2026-10-20", paid_date="2026-10-18", amount_thb=300,
        payee="MWA", account_matches_shop=False, evidence_ref="BILL-W-10",
    ))
    fixtures.business_liabilities.extend([
        dict(vendor_id="S04", liability_id="L-S04-01", lender_type="bank",
             monthly_repayment_thb=1500, outstanding_thb=9000,
             verification_status="verified", evidence_ref="LOAN-E-S04-01"),
        dict(vendor_id="S10", liability_id="L-S10-01", lender_type="informal",
             monthly_repayment_thb=2500, outstanding_thb=10000,
             verification_status="declared", evidence_ref=None),
    ])

    for number in range(1, 501):
        vendor_id = f"T{number:04d}"
        add_vendor(vendor_id, f"Sample shop {number:04d}", "Market shop", "Demo district", WINDOW_START)
        fixtures.applications.append(dict(
            vendor_id=vendor_id, purpose="Training example", requested_thb=10000,
            monthly_payment_budget_thb=0, refinance_liability_id=None,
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


@dataclass
class MixedAccountFixture:
    roster: list[dict]
    coverage: list[dict]
    account_transactions: list[dict]
    declared_counterparties: list[dict]


def load_mixed_account_fixture(*, include_employer_controls: bool = False) -> MixedAccountFixture:
    """Return an opt-in personal QR example with no overlapping merchant settlements.

    Employer controls exercise the classifier in isolation. The business-credit
    scenario excludes them by default.
    """
    vendor_id = "S11"
    roster = [dict(vendor_id=vendor_id, store_name="Canal snack stall",
                   stall_type="Snacks", district="Khlong San")]
    coverage = [dict(vendor_id=vendor_id, coverage_start=WINDOW_START.isoformat(),
                     coverage_end=WINDOW_END.isoformat())]
    transactions = []
    declarations = []

    def transaction(day, direction, amount, ref, kind="personal", memo=""):
        transactions.append(dict(
            tx_id=f"MX-{len(transactions) + 1:05d}", vendor_id=vendor_id,
            date=day.isoformat(), direction=direction, amount=amount,
            counterparty_ref=ref, counterparty_kind=kind, memo=memo,
        ))

    def declare(ref, role, status="declared"):
        declarations.append(dict(vendor_id=vendor_id, counterparty_ref=ref,
                                 declared_role=role, verification_status=status))

    declare("CP-FAMILY", "family")
    declare("CP-SUPPLIER", "supplier")
    for offset in range((WINDOW_END - WINDOW_START).days + 1):
        day = WINDOW_START + timedelta(days=offset)
        if day.weekday() == 6:
            continue
        for index, amount in enumerate((45, 75, 90)):
            transaction(day, "in", amount, f"CP-CUST-{offset:03d}-{index}")
        if day.weekday() == 0:
            transaction(day, "out", 150, "CP-SUPPLIER", "merchant", "ingredients")

    transaction(WINDOW_END, "in", 800, "CP-FAMILY", memo="gift")
    transaction(WINDOW_END, "in", 1200, "CP-OWN", "own_account")
    transaction(WINDOW_END, "in", 2000, "CP-LENDER", "lender")
    if include_employer_controls:
        declare("CP-EMPLOYER", "employer", "verified")
        declare("CP-ROUNDTRIP", "employer")
        for weeks in (5, 4, 3):
            day = WINDOW_END - timedelta(weeks=weeks)
            transaction(day, "in", 500, "CP-EMPLOYER", "merchant", "wage")
            transaction(day, "in", 400, "CP-ROUNDTRIP", memo="wage")
            transaction(day + timedelta(days=1), "out", 400, "CP-ROUNDTRIP")

    return MixedAccountFixture(roster, coverage, transactions, declarations)
