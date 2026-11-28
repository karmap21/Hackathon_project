"""Lender workspace: applicant queue, case evidence, collateral and portfolio."""
from __future__ import annotations

import streamlit as st

from views.components import (STATUS, basis_line, chip, esc, heading, md, reason_list, receipts_chart,
                              score_block, store_header, terms_grid)
from views.data import Demo, pct, present, thb
from views.theme import icon

ASSET_STATUS = {
    "supported_owned": ("offer", "check", "Supported, owned"),
    "leased_or_third_party": ("pending", "info", "Leased or third party"),
    "unverified": ("review", "flag", "Unverified"),
}


def _portfolio(demo: Demo) -> None:
    p = demo.portfolio
    counts = p.get("counts", {})
    n = lambda k: int(counts.get(k, 0))  # noqa: E731
    lgd = p.get("loss_given_default", 0.5)
    md(f"""
    <section class="vc-panel" aria-label="Portfolio">
      {heading("Portfolio", "พอร์ตสินเชื่อ")}
      <dl class="vc-dl four">
        <div><dt>Offered principal</dt><dd class="vc-num">{thb(p.get('total_principal_thb'))}</dd></div>
        <div><dt>Expected loss · LGD {pct(lgd)}</dt><dd class="vc-num">{thb(p.get('expected_loss_thb'), 2)}</dd></div>
        <div><dt>Offers</dt><dd class="vc-num">{n('illustrative_offer')} of {len(demo.assessments)}</dd></div>
        <div><dt>Referred or not scored</dt><dd class="vc-num sm">{n('manual_review')} review · {n('insufficient_history')} short · {n('no_offer')} none</dd></div>
      </dl>
      <div class="vc-basis"><span>Review cases and short histories add nothing to offered exposure.</span></div>
    </section>""")


def _select(vendor_id: str) -> None:
    st.session_state.vendor_id = vendor_id


def _queue(demo: Demo, selected: str) -> None:
    md(f'<div class="vc-section">{heading("Applicants", "ผู้สมัคร")}</div>')
    rows = demo.assessments.merge(demo.roster, on="vendor_id")
    order = {"manual_review": 0, "illustrative_offer": 1, "no_offer": 2, "insufficient_history": 3}
    rows = rows.assign(_o=rows.status.map(order)).sort_values(["_o", "vendor_id"])
    with st.container(key="applist"):
        for r in rows.itertuples():
            amount = thb(r.principal_thb) if present(r.principal_thb) else "No amount"
            label = f"{r.store_name}  \n{STATUS[r.status][3]} · {amount}"
            st.button(label, key=f"app-{r.vendor_id}", use_container_width=True,
                      type="primary" if r.vendor_id == selected else "secondary",
                      on_click=_select, args=(r.vendor_id,))


def _collateral(demo: Demo, vendor_id: str) -> None:
    c = demo.collateral[demo.collateral.vendor_id == vendor_id]
    if c.empty:
        body = '<p style="color:var(--ink-2);margin:0">No business assets were offered for this applicant.</p>'
    else:
        items = []
        for r in c.itertuples():
            cls, ic, label = ASSET_STATUS.get(r.verification_status, ("pending", "info", r.verification_status))
            lien = "Liens unknown" if r.encumbrance_status == "unknown" else f"Liens: {esc(r.encumbrance_status)}"
            items.append(f"""<li><span class="t">{esc(r.asset_type)}</span>
              <span class="vc-chip {cls}">{icon(ic, 14, 2.25)}{label}</span>
              <span class="m">Evidence: {esc(r.evidence_ref)} · {lien}</span></li>""")
        body = f'<ul class="vc-assets">{"".join(items)}</ul>'
    md(f"""<section class="vc-panel">{heading("Collateral evidence", "หลักประกัน")}{body}
      <div class="vc-basis"><span>Collateral sits outside the cash-flow score and the automatic terms.
      The lender decides pledge eligibility and value.</span></div></section>""")


def _case(demo: Demo, a: dict) -> None:
    store_header(a, lender=True)
    flagged = a.get("review_reasons") if a["status"] == "manual_review" else ()
    if a["status"] == "illustrative_offer":
        decision = terms_grid(a) + (f'<div class="vc-basis"><span>Expected loss on this offer '
                                    f'{thb(a.get("expected_loss_thb"), 2)} · estimated default risk '
                                    f'{pct(a.get("pd_demo"))}</span><span>Assumed budget '
                                    f'{thb(a.get("monthly_payment_budget_thb"))} a month</span></div>')
    else:
        decision = (f'<p style="margin:0;color:var(--ink-2);line-height:1.5">'
                    f'No automatic amount. This case adds ฿0 to offered exposure.</p>'
                    f'<div class="vc-next">{icon("arrow", 18, 2.25)}<span><b>Next step.</b> '
                    f'{esc(a.get("next_step", ""))}</span></div>')
    md(f'<section class="vc-panel">{heading("Decision", "ผลการพิจารณา")}{decision}</section>')

    left, right = st.columns([1.35, 1], gap="medium")
    with left:
        md(f"""<section class="vc-panel">{heading("Evidence and reasons", "หลักฐานและเหตุผล")}
          {reason_list(a.get('reasons'), flagged) or '<p style="color:var(--ink-2);margin:0">Not scored: under 90 covered days.</p>'}
        </section>""")
    with right:
        extra = ""
        if present(a.get("top_business_buyer_share")) or present(a.get("final14_to_baseline_ratio")):
            share = pct(a.get("top_business_buyer_share"))
            surge = (f"{float(a['final14_to_baseline_ratio']):.1f}×"
                     if present(a.get("final14_to_baseline_ratio")) else "Not measurable")
            extra = (f'<dl class="vc-dl" style="margin-top:14px"><div><dt>Largest buyer share</dt>'
                     f'<dd class="vc-num">{share}</dd></div><div><dt>Final 14 days vs baseline</dt>'
                     f'<dd class="vc-num">{surge}</dd></div></dl>')
        md(f'<section class="vc-panel">{heading("Score", "คะแนน")}{score_block(a)}{extra}</section>')

    with st.container(key="panel-lchart"):
        md(heading("Receipts", "ยอดขาย"))
        receipts_chart(demo.daily, a["vendor_id"], height=220)
        md(basis_line(a))
    _collateral(demo, a["vendor_id"])


def render(demo: Demo, a: dict) -> None:
    _portfolio(demo)
    wide = st.columns([1, 2.1], gap="large")
    with wide[0]:
        _queue(demo, a["vendor_id"])
    with wide[1]:
        _case(demo, a)
