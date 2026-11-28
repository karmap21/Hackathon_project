"""The UI's only door to the backend: `load_demo` and `export_profile`.

Uses the team pipeline (`src.pipeline`, `src.export`) when it exists and falls
back to the UI sample otherwise. The UI formats values; it never computes
scores, terms or decisions.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import pandas as pd
import streamlit as st

try:  # Karma's integration branch
    from src.pipeline import load_demo as _load_demo  # type: ignore
    from src.export import export_profile as _export_profile  # type: ignore
    USING_SAMPLE = False
except Exception:  # pragma: no cover - until the pipeline lands
    from views.sample_demo import export_profile as _export_profile
    from views.sample_demo import load_demo as _load_demo
    USING_SAMPLE = True


def _df(x) -> pd.DataFrame:
    return x if isinstance(x, pd.DataFrame) else pd.DataFrame(x)


@dataclass
class Demo:
    roster: pd.DataFrame
    daily: pd.DataFrame
    assessments: pd.DataFrame
    portfolio: dict
    collateral: pd.DataFrame


@st.cache_resource(show_spinner=False)
def get_demo(seed: int = 42, as_of: str = "2026-10-31") -> Demo:
    d = _load_demo(seed=seed, as_of=as_of)
    portfolio = d.portfolio if isinstance(d.portfolio, dict) else _df(d.portfolio).to_dict("records")[0]
    return Demo(_df(d.roster), _df(d.daily), _df(d.assessments), portfolio, _df(d.collateral))


def assessment(demo: Demo, vendor_id: str) -> dict:
    a = demo.assessments[demo.assessments.vendor_id == vendor_id].iloc[0].to_dict()
    r = demo.roster[demo.roster.vendor_id == vendor_id].iloc[0].to_dict()
    return {**r, **a}


def profile_bytes(a: dict) -> bytes:
    return _export_profile(a)


# ── Formatting ────────────────────────────────────────────────────────────
def present(x) -> bool:
    if x is None:
        return False
    try:
        return not (isinstance(x, float) and math.isnan(x))
    except TypeError:
        return True


def thb(x, decimals: int | None = None) -> str:
    if not present(x):
        return "—"
    x = float(x)
    if decimals is None:
        decimals = 0 if abs(x - round(x)) < 0.005 else 2
    return f"฿{x:,.{decimals}f}"


def pct(x) -> str:
    return "—" if not present(x) else f"{float(x) * 100:g}%"


def day(iso: str | None) -> str:
    if not present(iso):
        return "—"
    t = pd.Timestamp(iso)
    return f"{t.day} {t.strftime('%b %Y')}"


def as_list(x) -> list:
    if isinstance(x, (list, tuple)):
        return list(x)
    if hasattr(x, "tolist"):
        return list(x.tolist())
    return [] if not present(x) or x == "" else [x]
