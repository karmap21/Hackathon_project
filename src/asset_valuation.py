"""Illustrative value estimates for business assets offered as collateral.

Owner: Yash, for Rishabh's collateral register (src/collateral.py) to call.

These are made-up demo prices, not an appraisal and not market data. The lender sees the
estimate next to the ownership status; it never changes the score or the automatic offer.

    estimated_value_thb = new_price_thb * max(RESIDUAL_FLOOR, 1 - age_years / useful_life_years)

Straight-line depreciation over the asset's useful life, never below 20% of the new price.
If the asset's age is unknown we assume ASSUMED_AGE_YEARS and say so in value_basis.
Only assets with supported ownership get a value. Leased, third-party and unverified assets
get a null estimate, because their value is not the shop's to pledge.
"""

from __future__ import annotations

import pandas as pd

# asset type (lower case) -> (illustrative new price THB, useful life in years)
PRICE_TABLE = {
    "freezer": (15_000, 7),
    "refrigerator": (14_000, 8),
    "oven": (12_000, 8),
    "mixer": (6_000, 5),
    "noodle cart": (12_000, 6),
    "food cart": (12_000, 6),
    "gas stove": (3_000, 5),
    "display cabinet": (8_000, 8),
    "motorbike": (45_000, 8),
    "sewing machine": (7_000, 10),
}
RESIDUAL_FLOOR = 0.20
ASSUMED_AGE_YEARS = 3
SUPPORTED = "supported_owned"
LABEL = "Illustrative estimate from a demo price table, not an appraisal."


def estimate_value(asset_type: str, age_years: float | None = None) -> tuple[float | None, str]:
    """Return (estimated_value_thb, value_basis) for one asset."""
    entry = PRICE_TABLE.get(str(asset_type).strip().lower())
    if entry is None:
        return None, f"No demo price for '{asset_type}'. The lender values it directly."
    price, life = entry
    assumed = age_years is None or pd.isna(age_years)
    age = ASSUMED_AGE_YEARS if assumed else max(0.0, float(age_years))
    value = round(price * max(RESIDUAL_FLOOR, 1 - age / life), 2)
    age_text = f"age assumed {ASSUMED_AGE_YEARS} years" if assumed else f"{age:g} years old"
    return value, f"฿{price:,} new, {life}-year life, {age_text}. {LABEL}"


def estimate_asset_values(assets, as_of=None) -> pd.DataFrame:
    """Add estimated_value_thb and value_basis to a collateral register.

    Expects asset_type and verification_status; uses acquired_year when present.
    """
    frame = assets.copy() if isinstance(assets, pd.DataFrame) else pd.DataFrame(list(assets))
    year = pd.Timestamp(str(as_of)[:10]).year if as_of is not None else None
    values, bases = [], []
    for row in frame.to_dict(orient="records"):
        if row.get("verification_status") != SUPPORTED:
            values.append(None)
            bases.append("Not valued: ownership is not supported for this shop.")
            continue
        acquired = row.get("acquired_year")
        age = None if acquired is None or pd.isna(acquired) or year is None else year - int(acquired)
        value, basis = estimate_value(row.get("asset_type"), age)
        values.append(value)
        bases.append(basis)
    frame["estimated_value_thb"] = values
    frame["value_basis"] = bases
    return frame
