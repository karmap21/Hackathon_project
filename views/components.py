"""Shared UI pieces for both workspaces."""
from __future__ import annotations

import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from views.data import as_list, day, present, thb
from views.theme import icon, oklch_hex

# status → (css class, icon, vendor title, lender title, Thai)
STATUS = {
    "illustrative_offer": ("offer", "check", "Illustrative offer", "Offer", "ข้อเสนอเบื้องต้น"),
    "manual_review": ("review", "flag", "Needs a quick review", "Manual review", "รอตรวจสอบ"),
    "no_offer": ("stop", "stop", "No offer yet", "No offer", "ยังไม่มีข้อเสนอ"),
    "insufficient_history": ("pending", "clock", "Not enough history yet", "Insufficient history",
                             "ประวัติยังไม่พอ"),
}


def esc(s) -> str:
    return html.escape(str(s))


def md(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


def chip(status: str, lender: bool = False) -> str:
    cls, ic, vt, lt, _ = STATUS.get(status, ("pending", "info", status, status, ""))
    return f'<span class="vc-chip {cls}">{icon(ic, 15, 2.25)}{esc(lt if lender else vt)}</span>'


def heading(en: str, th: str | None = None) -> str:
    sub = f'<span class="vc-th" lang="th">{esc(th)}</span>' if th else ""
    return f"<h2>{esc(en)}{sub}</h2>"


def app_bar(using_sample: bool) -> None:
    label = "Synthetic demo data" + (" · UI sample" if using_sample else "")
    md(f"""
    <div class="vc-bar">
      <div class="vc-brand"><span class="vc-mark">{icon('shield', 17, 2.25)}</span>VendorCredit</div>
      <span class="vc-synth">{label}</span>
    </div>""")


def store_header(a: dict, lender: bool = False) -> None:
    md(f"""
    <div class="vc-store">
      <h1>{esc(a['store_name'])}</h1>
      <div class="vc-meta">{esc(a['stall_type'])} · {esc(a['district'])}, Bangkok</div>
      <div style="margin-top:10px">{chip(a['status'], lender)}</div>
    </div>""")


def reason_list(reasons, flagged=()) -> str:
    items = []
    for r in as_list(flagged):
        items.append(f'<li><span class="vc-dot flag">{icon("flag", 15, 2.25)}</span><span>{esc(r)}</span></li>')
    for r in as_list(reasons):
        text, direction = (r.get("text", ""), r.get("direction", "")) if isinstance(r, dict) else (r, "")
        low = str(text).lower()
        if not direction:
            direction = "pos" if "helped" in low else "neg" if ("lower" in low or "hurt" in low) else "neu"
        ic = {"pos": "up", "neg": "down"}.get(direction, "info")
        items.append(f'<li><span class="vc-dot {direction}">{icon(ic, 15, 2.25)}</span><span>{esc(text)}</span></li>')
    return f'<ul class="vc-reasons">{"".join(items)}</ul>' if items else ""


def basis_line(a: dict) -> str:
    return f"""
    <div class="vc-basis">
      <span><b>Covered</b> {day(a.get('coverage_start'))} – {day(a.get('coverage_end'))}</span>
      <span><b>As of</b> {day(a.get('as_of'))}</span>
      <span><b>Source</b> {esc(a.get('source_label', 'Synthetic data'))}</span>
    </div>"""


def score_block(a: dict) -> str:
    if not present(a.get("score")):
        return f"""<div class="vc-score"><b>—</b><span>Not scored</span></div>
        <p style="color:var(--ink-2);margin:8px 0 0">A score needs at least 90 covered days of receipts.</p>"""
    s = int(a["score"])
    band = a.get("band") or ""
    order = ["D", "C", "B", "A"]
    cells = "".join(f'<i class="{"on" if b == band else ""}"></i>' for b in order)
    labels = "".join(f"<span>{b}</span>" for b in ["D · below 550", "C · 550", "B · 650", "A · 750"])
    return f"""
    <div class="vc-score"><b class="vc-num">{s}</b><span>Band {esc(band)} · out of 850</span></div>
    <div class="vc-scale" role="img" aria-label="Score band {esc(band)}">{cells}</div>
    <div class="vc-scale-labels">{labels}</div>"""


def receipts_chart(daily: pd.DataFrame, vendor_id: str, height: int = 260) -> None:
    d = daily[daily.vendor_id == vendor_id].copy()
    d["date"] = pd.to_datetime(d["date"])
    cov = d[d.covered.astype(bool)]
    accent, ink3, grid = oklch_hex("accent"), oklch_hex("ink-3"), oklch_hex("sunken")
    fig = go.Figure()
    uncovered = d[~d.covered.astype(bool)]
    if len(uncovered):
        fig.add_vrect(x0=uncovered.date.min(), x1=uncovered.date.max() + pd.Timedelta(days=1),
                      fillcolor=grid, line_width=0, layer="below")
        fig.add_annotation(x=uncovered.date.min() + (uncovered.date.max() - uncovered.date.min()) / 2,
                           y=1, yref="paper", text="No statement for these dates", showarrow=False,
                           font=dict(size=12, color=ink3), yanchor="top")
    fig.add_bar(x=cov.date, y=cov.gross_receipts_thb, marker_color=oklch_hex("accent-soft"),
                marker_line_width=0, name="Daily receipts",
                hovertemplate="%{x|%d %b}<br>฿%{y:,.0f}<extra></extra>")
    if len(cov) >= 7:
        roll = cov.set_index("date").gross_receipts_thb.rolling(7, min_periods=4).mean()
        fig.add_scatter(x=roll.index, y=roll.values, mode="lines", line=dict(color=accent, width=2.5),
                        name="7-day average", hovertemplate="%{x|%d %b}<br>7-day avg ฿%{y:,.0f}<extra></extra>")
    fig.update_layout(
        height=height, margin=dict(l=0, r=0, t=8, b=0), bargap=0.15,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="-apple-system, BlinkMacSystemFont, Inter, sans-serif", size=13, color=ink3),
        showlegend=False, hovermode="x unified", dragmode=False,
        xaxis=dict(showgrid=False, fixedrange=True, tickformat="%b", dtick="M1",
                   range=[d.date.min(), d.date.max() + pd.Timedelta(days=1)]),
        yaxis=dict(gridcolor="rgba(15,23,42,0.07)", zeroline=False, fixedrange=True,
                   tickprefix="฿", tickformat="~s", nticks=4),
    )
    st.plotly_chart(fig, use_container_width=True,
                    config={"displayModeBar": False, "scrollZoom": False, "staticPlot": False})
    zero_days = int((cov.gross_receipts_thb == 0).sum())
    sw = 'display:inline-block;vertical-align:middle;margin-right:6px;border-radius:2px;'
    legend = (f'<i style="{sw}width:16px;height:3px;background:{accent}"></i>7-day average'
              f'<i style="{sw}width:10px;height:12px;margin-left:14px;background:{oklch_hex("accent-soft")};'
              f'border:1px solid rgb(15 23 42 / 0.12)"></i>Daily receipts')
    note = f" · {zero_days} covered days with no sales count as ฿0" if zero_days else ""
    md(f'<div class="vc-basis" style="margin-top:4px"><span>{legend}</span>'
       f'<span>{len(cov)} covered days{note}</span></div>')


def terms_grid(a: dict) -> str:
    def cell(label, value):
        return f"<div><dt>{label}</dt><dd class='vc-num'>{value}</dd></div>"
    return ('<dl class="vc-dl four">'
            + cell("Principal", thb(a.get("principal_thb")))
            + cell("Term", f"{int(a['term_months'])} months" if present(a.get("term_months")) else "—")
            + cell("Rate", f"{a['annual_rate']:.0%} a year" if present(a.get("annual_rate")) else "—")
            + cell("Monthly payment", thb(a.get("payment_thb"), 2) if present(a.get("payment_thb")) else "—")
            + "</dl>")
