"""Estimate what a vendor's assets might be worth and whether they could be collateral.

Owner: Rishabh. The vendor enters each asset with a few details (type, size,
age or purchase year, purchase price, condition, gold weight). A very basic
depreciation model gives a **rough estimate**, not a valuation. A lender would
still inspect, value and decide. Collateral stays outside the cash-flow score
and the automatic offer.

Methods (all prices are demo assumptions, shown on screen as such):
- building (house, shophouse): floor area x build cost per m2, minus 2% a year
  of age, never below 30% of new. Plus land if the plot size is given.
- condo: floor area x price per m2, minus 1.5% a year, never below 40%.
- land: plot size in square wah x price per square wah. No depreciation.
- vehicle: purchase price, minus 15% a year (declining balance), never below 10%.
- equipment (freezer, oven, cart, ...): straight line over its useful life to a
  10% salvage value.
- gold: weight in baht-weight x gold price. No depreciation.
Condition: good 1.0, fair 0.85, poor 0.6.

Lendable value = estimate x loan-to-value for the category (land and
buildings 60%, vehicles 50%, equipment 30%, gold 80%).

Collateral status:
- eligible / eligible_pending_lien_check: ownership document matches, not pledged
- not_owned: leased or someone else's
- needs_ownership_document: claimed as owned with no matching document
- already_pledged: the evidence shows an existing lien
- financed_by_this_loan: the thing being bought with this loan cannot secure it
- too_small: lendable value under ฿2,000
"""
from __future__ import annotations

import re

import pandas as pd

SQFT_PER_SQM = 10.7639
VALUATION_YEAR = 2026

# Demo price assumptions, THB. Replace with a partner lender's tables in a pilot.
BUILD_COST_PER_SQM = {"house": 15000, "shophouse": 14000, "building": 14000}
CONDO_PRICE_PER_SQM = 60000
LAND_PRICE_PER_SQWAH = {"metro": 60000, "provincial": 8000, "unknown": 20000}
GOLD_PRICE_PER_BAHT_WEIGHT = 45000
DEFAULT_NEW_PRICE = {
    "motorbike": 50000, "pickup": 700000, "car": 600000, "tuk-tuk": 200000,
    "freezer": 15000, "fridge": 12000, "oven": 20000, "cart": 12000, "mixer": 8000,
    "stove": 6000, "sewing machine": 10000, "equipment": 10000,
}
USEFUL_LIFE_YEARS = {"freezer": 8, "fridge": 8, "oven": 8, "cart": 5, "mixer": 5, "stove": 5,
                     "sewing machine": 10, "equipment": 5}
CONDITION = {"good": 1.0, "fair": 0.85, "poor": 0.6}
LOAN_TO_VALUE = {"building": 0.60, "condo": 0.60, "land": 0.60, "vehicle": 0.50,
                 "equipment": 0.30, "gold": 0.80}
MIN_LENDABLE_THB = 2000

CATEGORY = {
    "house": "building", "shophouse": "building", "building": "building", "condo": "condo",
    "land": "land", "motorbike": "vehicle", "pickup": "vehicle", "car": "vehicle",
    "tuk-tuk": "vehicle", "gold": "gold",
}

REGISTER_COLUMNS = [
    "vendor_id", "asset_id", "asset_type", "category", "ownership_claim", "verification_status",
    "encumbrance_status", "estimated_value_thb", "lendable_value_thb", "loan_to_value",
    "collateral_status", "valuation_basis", "notes",
]


def _records(table) -> pd.DataFrame:
    return table.copy() if isinstance(table, pd.DataFrame) else pd.DataFrame(list(table or []))


def _num(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return None if pd.isna(number) else number


def _age(asset: dict, notes: list, assumed: float) -> float:
    age = _num(asset.get("age_years"))
    year = _num(asset.get("purchase_year")) or _num(asset.get("year_built"))
    if age is None and year is not None:
        age = max(0.0, VALUATION_YEAR - year)
    if age is None:
        notes.append(f"Age not given, assumed {assumed:g} years")
        age = assumed
    return age


def _area_sqm(asset: dict):
    sqm = _num(asset.get("size_sqm"))
    sqft = _num(asset.get("size_sqft"))
    if sqm is None and sqft is not None:
        sqm = sqft / SQFT_PER_SQM
    return sqm


def estimate_value(asset: dict, region: str = "unknown") -> tuple[float | None, str, list]:
    """Return (estimated_value_thb, basis, notes) for one asset. None when it can't be estimated."""
    kind = str(asset.get("asset_type", "")).strip().lower()
    category = CATEGORY.get(kind, "equipment")
    condition = str(asset.get("condition") or "good").lower()
    factor = CONDITION.get(condition, 1.0)
    notes = []
    price = _num(asset.get("purchase_price_thb"))

    if category in ("building", "condo"):
        sqm = _area_sqm(asset)
        if sqm is None:
            return None, "Floor area needed", ["Enter the floor area (square feet or m²)"]
        age = _age(asset, notes, 15)
        if category == "condo":
            new = sqm * CONDO_PRICE_PER_SQM
            remaining = max(0.40, 1 - 0.015 * age)
            basis = f"{sqm:,.0f} m² x ฿{CONDO_PRICE_PER_SQM:,}/m², {age:g} years old (-1.5%/yr, floor 40%)"
        else:
            rate = BUILD_COST_PER_SQM.get(kind, BUILD_COST_PER_SQM["building"])
            new = sqm * rate
            remaining = max(0.30, 1 - 0.02 * age)
            basis = f"{sqm:,.0f} m² x ฿{rate:,}/m² build cost, {age:g} years old (-2%/yr, floor 30%)"
        value = new * remaining * factor
        plot = _num(asset.get("land_sqwah"))
        if plot:
            land = plot * LAND_PRICE_PER_SQWAH[region]
            value += land
            basis += f" + {plot:g} sq wah land at ฿{LAND_PRICE_PER_SQWAH[region]:,}"
        return value, basis, notes

    if category == "land":
        plot = _num(asset.get("land_sqwah"))
        if plot is None and _num(asset.get("size_sqm")) is not None:
            plot = _num(asset.get("size_sqm")) / 4  # 1 square wah = 4 m²
        if plot is None:
            return None, "Plot size needed", ["Enter the plot size (square wah or m²)"]
        rate = LAND_PRICE_PER_SQWAH[region]
        return plot * rate, f"{plot:g} sq wah x ฿{rate:,}/sq wah ({region} demo price)", notes

    if category == "gold":
        weight = _num(asset.get("weight_baht"))
        if weight is None:
            return None, "Weight needed", ["Enter the weight in baht-weight"]
        return weight * GOLD_PRICE_PER_BAHT_WEIGHT, f"{weight:g} baht-weight x ฿{GOLD_PRICE_PER_BAHT_WEIGHT:,}", notes

    if price is None:
        price = DEFAULT_NEW_PRICE.get(kind, DEFAULT_NEW_PRICE["equipment"] if category == "equipment" else None)
        notes.append(f"Purchase price not given, used a typical new price of ฿{price:,.0f}")
    if category == "vehicle":
        age = _age(asset, notes, 5)
        remaining = max(0.10, 0.85 ** age)
        basis = f"฿{price:,.0f} new, {age:g} years old (-15%/yr, floor 10%)"
    else:
        life = USEFUL_LIFE_YEARS.get(kind, USEFUL_LIFE_YEARS["equipment"])
        age = _age(asset, notes, life / 2)
        remaining = max(0.10, 1 - 0.9 * age / life)
        basis = f"฿{price:,.0f} new, {age:g} of {life} years used (straight line to 10%)"
    if factor != 1.0:
        basis += f", {condition} condition x{factor}"
    return price * remaining * factor, basis, notes


def assess_assets(asset_claims, asset_evidence, roster=None, applications=None) -> pd.DataFrame:
    """Collateral register: one row per claimed asset with estimate, lendable value and status."""
    claims = _records(asset_claims)
    if claims.empty:
        return pd.DataFrame(columns=REGISTER_COLUMNS)
    evidence = _records(asset_evidence)
    proofs = {}
    for row in evidence.to_dict(orient="records"):
        proofs[(row["vendor_id"], row["asset_id"], row.get("evidence_ref"))] = row
    regions = {}
    if roster is not None:
        from .obligations import region_of
        for shop in _records(roster).to_dict(orient="records"):
            regions[shop["vendor_id"]] = region_of(shop.get("district"), shop.get("province"))
    purposes = {}
    if applications is not None:
        purposes = {a["vendor_id"]: str(a.get("purpose") or "").lower()
                    for a in _records(applications).to_dict(orient="records")}

    rows = []
    for asset in claims.to_dict(orient="records"):
        vendor_id = asset["vendor_id"]
        kind = str(asset.get("asset_type", "")).strip().lower()
        category = CATEGORY.get(kind, "equipment")
        proof = proofs.get((vendor_id, asset["asset_id"], asset.get("evidence_ref")))
        evidence_type = proof.get("evidence_type") if proof else None
        encumbrance = (proof or {}).get("encumbrance_status") or "unknown"
        claim = str(asset.get("ownership_claim") or "").lower()

        if evidence_type == "ownership_document" and claim == "owned":
            verification = "supported_owned"
        elif evidence_type == "lease_document" or claim in ("leased", "rented", "third_party"):
            verification = "leased_or_third_party"
        else:
            verification = "unverified"

        value, basis, notes = estimate_value(asset, regions.get(vendor_id, "unknown"))
        ltv = LOAN_TO_VALUE[category]
        lendable = None if value is None else value * ltv

        purpose = purposes.get(vendor_id, "")
        bought_with_loan = bool(kind) and "refinance" not in purpose and re.search(rf"\b{re.escape(kind)}\b", purpose)
        if bool(asset.get("financed_by_this_loan")) or bought_with_loan:
            status = "financed_by_this_loan"
            notes.append("The item this loan pays for cannot also secure it")
        elif verification == "leased_or_third_party":
            status = "not_owned"
        elif verification == "unverified":
            status = "needs_ownership_document"
            notes.append("Upload a receipt, registration book or title deed in the shop's name")
        elif encumbrance in ("pledged", "lien"):
            status = "already_pledged"
        elif lendable is not None and lendable < MIN_LENDABLE_THB:
            status = "too_small"
        elif value is None:
            status = "needs_details"
        else:
            status = "eligible" if encumbrance == "none" else "eligible_pending_lien_check"

        rows.append(dict(
            vendor_id=vendor_id, asset_id=asset["asset_id"], asset_type=asset.get("asset_type"),
            category=category, ownership_claim=asset.get("ownership_claim"),
            verification_status=verification, encumbrance_status=encumbrance,
            estimated_value_thb=None if value is None else round(value, -2),
            lendable_value_thb=None if lendable is None else round(lendable, -2),
            loan_to_value=ltv, collateral_status=status, valuation_basis=basis, notes=notes,
        ))
    return pd.DataFrame(rows, columns=REGISTER_COLUMNS)


def collateral_summary(register: pd.DataFrame) -> pd.DataFrame:
    """Per shop: estimated value of all assets and lendable value of eligible ones."""
    columns = ["vendor_id", "assets", "eligible_assets", "estimated_value_thb", "eligible_lendable_thb"]
    if register.empty:
        return pd.DataFrame(columns=columns)
    eligible = register["collateral_status"].str.startswith("eligible")
    summary = register.assign(
        assets=1, eligible_assets=eligible.astype(int),
        eligible_lendable_thb=register["lendable_value_thb"].where(eligible, 0).fillna(0),
        estimated_value_thb=register["estimated_value_thb"].fillna(0),
    ).groupby("vendor_id", as_index=False)[columns[1:]].sum()
    return summary[columns]
