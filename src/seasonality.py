"""Stall-type seasonal profiles. Demo assumptions, never observed data.

Owner: Rishabh. Each profile gives an index per calendar month with mean 1.0.
An index of 0.85 means the stall usually sells 15% less than its average
month. Bangkok's rainy season runs roughly June to October, which hits cold
drinks and outdoor snacks hardest. Flowers peak around Valentine's Day,
Songkran and Mother's Day (12 August).

review.py divides daily receipts by the month's index so an expected seasonal
change does not look like a surge or a collapse. policy.py (next) uses the
quietest month to cap the loan.
"""
from __future__ import annotations

FLAT = (1.0,) * 12

_RAW_PROFILES = {
    #            Jan   Feb   Mar   Apr   May   Jun   Jul   Aug   Sep   Oct   Nov   Dec
    "Juice":   (1.10, 1.15, 1.25, 1.25, 1.00, 0.90, 0.85, 0.85, 0.80, 0.85, 0.95, 1.05),
    "Tea":     (1.10, 1.15, 1.25, 1.25, 1.00, 0.90, 0.85, 0.85, 0.80, 0.85, 0.95, 1.05),
    "Som tam": (1.10, 1.10, 1.15, 1.10, 1.00, 0.95, 0.90, 0.85, 0.80, 0.85, 1.10, 1.10),
    "Flowers": (0.90, 1.30, 0.90, 1.10, 0.90, 0.90, 1.00, 1.20, 0.90, 0.90, 1.00, 1.00),
}


def _normalise(indices) -> tuple[float, ...]:
    if len(indices) != 12 or min(indices) <= 0:
        raise ValueError("A seasonal profile needs 12 positive monthly indices")
    mean = sum(indices) / 12
    return tuple(value / mean for value in indices)


SEASONAL_PROFILES: dict[str, tuple[float, ...]] = {
    stall_type: _normalise(indices) for stall_type, indices in _RAW_PROFILES.items()
}


def profile_for(stall_type) -> tuple[float, ...]:
    """Monthly indices for a stall type. Unknown types fall back to flat."""
    return SEASONAL_PROFILES.get(stall_type, FLAT)


def monthly_index(stall_type, month: int) -> float:
    """Index for calendar month 1-12."""
    return profile_for(stall_type)[month - 1]


def low_season_index(stall_type) -> float:
    """The quietest month's index, used to keep repayments affordable all year."""
    return min(profile_for(stall_type))
