"""Merchant workspace: the vendor's own view of their assessment."""
from __future__ import annotations

import streamlit as st

from views.components import (STATUS, basis_line, esc, heading, md, reason_list, receipts_chart,
                              score_block, store_header)
from views.data import Demo, day, present, profile_bytes, thb
from views.theme import icon


def _offer_panel(a: dict) -> None:
    covers = present(a.get("principal_thb")) and float(a["principal_thb"]) >= float(a["requested_thb"])
    verdict = (f"Covers the full {esc(a['purpose'].lower())}." if covers else
               f"Covers {thb(a['principal_thb'])} of the {thb(a['requested_thb'])} you asked for.")
    arrow = f'<div class="vc-eq-arrow">{icon("arrow", 22, 2)}</div>'
    md(f"""
    <section class="vc-panel" aria-label="Your offer">
      {heading("Your offer", "ข้อเสนอของคุณ")}
      <div class="vc-eq">
        <div class="vc-eq-step">
          <div class="vc-eq-label">{esc(a['purpose'])}</div>
          <div class="vc-eq-value vc-num">{thb(a['requested_thb'])}</div>
          <div class="vc-eq-note">What you asked for</div>
        </div>
        {arrow}
        <div class="vc-eq-step">
          <div class="vc-eq-label">Illustrative offer</div>
          <div class="vc-eq-value vc-num">{thb(a['principal_thb'])}</div>
          <div class="vc-eq-note">{int(a['term_months'])} months · {a['annual_rate']:.0%} a year · no fees</div>
        </div>
        {arrow}
        <div class="vc-eq-step hero">
          <div class="vc-eq-label">Monthly payment <span class="vc-th" lang="th" style="display:inline;margin-left:4px">ค่างวดต่อเดือน</span></div>
          <div class="vc-eq-value vc-num">{thb(a['payment_thb'], 2)}<small>/ month</small></div>
          <div class="vc-eq-note">Your budget after business costs: {thb(a['monthly_payment_budget_thb'])} a month</div>
        </div>
      </div>
      <div class="vc-verdict">{icon("check", 18, 2.25)}<span>{verdict}</span></div>
    </section>""")


def _outcome_panel(a: dict) -> None:
    cls, ic, title, _, th = STATUS[a["status"]]
    body = {
        "manual_review": "Some activity in your receipts needs a person to look at it before any amount is offered.",
        "no_offer": "Your sales history was assessed, but there is no room in your monthly budget for a repayment.",
        "insufficient_history": f"We have {day(a.get('coverage_start'))} – {day(a.get('coverage_end'))} of "
                                f"statements. That is not yet enough to assess your business fairly.",
    }.get(a["status"], "")
    md(f"""
    <section class="vc-panel vc-outcome" aria-label="Result">
      {heading("Your result", "ผลการประเมิน")}
      <span class="vc-chip {cls}">{icon(ic, 15, 2.25)}{esc(title)}</span>
      <span class="vc-th" lang="th" style="display:inline;margin-left:8px">{esc(th)}</span>
      <h3>{esc(a['purpose'])} · {thb(a['requested_thb'])} requested</h3>
      <p>{esc(body)}</p>
      <div class="vc-next">{icon("arrow", 18, 2.25)}<span><b>Next step.</b> {esc(a['next_step'])}</span></div>
    </section>""")


def render(demo: Demo, a: dict) -> None:
    store_header(a)

    if a["status"] == "illustrative_offer":
        _offer_panel(a)
    else:
        _outcome_panel(a)

    left, right = st.columns([1.35, 1], gap="medium")
    with left:
        reasons = reason_list(a.get("reasons"))
        empty = ('<p style="color:var(--ink-2);margin:0">There are no reasons yet because there is not '
                 'enough covered history to score.</p>')
        md(f"""<section class="vc-panel">{heading("What shaped your result", "เหตุผลของผลการประเมิน")}
             {reasons or empty}</section>""")
    with right:
        md(f"""<section class="vc-panel">{heading("Your score", "คะแนนของคุณ")}{score_block(a)}</section>""")

    with st.container(key="panel-chart"):
        md(heading("Six months of receipts", "ประวัติยอดขาย"))
        receipts_chart(demo.daily, a["vendor_id"])
        md(basis_line(a))

    data = profile_bytes(a)
    with st.container(key="panel-profile"):
        md(heading("Take your profile with you", "โปรไฟล์ของคุณ")
           + '<p style="color:var(--ink-2);margin:-4px 0 4px;line-height:1.5">A dated summary you can give to '
             'any lender. It holds totals, reasons and terms only, with no customer or payer records.</p>')
        with st.expander("Preview profile", expanded=False):
            md(f'<pre class="vc-profile">{esc(data.decode("utf-8"))}</pre>')
        st.download_button(
            "Download profile", data=data, type="primary", use_container_width=True,
            file_name=f"VendorCredit_{a['vendor_id']}_{a['as_of']}.txt", mime="text/plain",
            key=f"dl-{a['vendor_id']}",
        )
