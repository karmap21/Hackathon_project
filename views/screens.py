"""Home, Evidence and Profile screens. Score-first."""
from __future__ import annotations

import html
from datetime import date

import streamlit as st

from views.score_stub import (CATALOGUE, CEIL, FLOOR, GROUPS, MIN_ITEMS, NOTES, PERSONAS,
                              UPLOADABLE, ScoreResult, score)
from views import ledger
from views.report_pdf import build_pdf
from views.theme import icon

GROUP_TH = {"Bills": "ค่าบิล", "Housing": "ที่อยู่อาศัย", "Income": "รายได้", "Collateral": "หลักประกัน"}

STATUS_CHIP = {
    "verified": ("verified", "check", "Verified"),
    "checking": ("checking", "clock", "Checking"),
    "rejected": ("rejected", "x", "Not counted"),
}


def esc(s) -> str:
    return html.escape(str(s))


def md(markup: str) -> None:
    # Flatten indentation and blank lines so Markdown never reads HTML as a code block
    flat = " ".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(flat, unsafe_allow_html=True)


def _pct(s: int) -> float:
    return round((s - FLOOR) / (CEIL - FLOOR) * 100, 2)


def _greeting() -> str:
    return "Good morning"  # demo runs on hack day


# ── actions ──────────────────────────────────────────────────────────────
def add_evidence(eid: str) -> None:
    ev = st.session_state.evidence
    if eid in ev:
        return
    before = score(ev).score
    ev.append(eid)
    after = score(ev)
    st.session_state.prev_score = before
    st.session_state.last_added = eid
    title, pts, status = CATALOGUE[eid][1], CATALOGUE[eid][4], CATALOGUE[eid][5]
    if status == "rejected":
        now = f"Your score stays at {after.score}." if after.score else "It doesn’t count toward a score."
        st.toast(f"{title}: not counted. {now}", icon=":material/block:")
    elif status != "verified":
        st.toast(f"{title} added. We’re checking it.", icon=":material/schedule:")
    elif before is None and after.score is not None:
        st.toast(f"Your first score: {after.score}", icon=":material/celebration:")
    elif before is None:
        st.toast(f"{title} added. {after.needed} more to go.", icon=":material/check_circle:")
    else:
        st.toast(f"+{after.score - before} · {title}", icon=":material/trending_up:")


def go(tab: str) -> None:
    st.session_state.tab = tab


# ── shared pieces ────────────────────────────────────────────────────────
def hero(r: ScoreResult) -> None:
    prev = st.session_state.get("prev_score")
    if r.score is None:
        done = len(r.counted)
        steps = "".join(f'<i class="{"on" if i < done else ""}"></i>' for i in range(MIN_ITEMS))
        md(f"""
        <section class="vc-hero" aria-label="Your credit score">
          <div class="vc-hero-top"><span class="vc-hero-label">Your VendorCredit score</span></div>
          <div class="vc-empty-score">Add {r.needed} more piece{'s' if r.needed != 1 else ''} of evidence
            to get your first score</div>
          <div class="vc-hero-foot">Bills, rent or mortgage payments and things you own all count.</div>
          <div class="vc-steps" aria-hidden="true">{steps}</div>
          <div class="vc-flag" aria-hidden="true"></div>
        </section>""")
        return
    start = prev if prev is not None else max(FLOOR, r.score - 160)
    delta = ""
    if prev is not None and r.score != prev:
        delta = f'<span class="vc-delta">{icon("up", 16, 2.5)}+{r.score - prev} just now</span>'
    n = len(r.counted)
    center = (f'<span class="vc-ring-label">Credit score</span>'
              f'<span class="vc-ring-num"><span class="vc-count" style="--from:{start};--to:{r.score}" aria-hidden="true">'
              f'</span><span class="vc-sr">{r.score}</span></span>'
              f'<span class="vc-ring-of">out of 850</span>')
    md(f"""
    <section class="vc-hero" aria-label="Your credit score">
      <div class="vc-hero-top"><span class="vc-hero-label">Your VendorCredit score</span>{delta}</div>
      <div class="vc-hero-ring">{ring(r.score, start, "lg", center)}
        <span class="vc-band vc-ring-band">{esc(r.band_label)} · {esc(r.band)}</span></div>
      <div class="vc-hero-foot">Built from {n} verified piece{'s' if n != 1 else ''} of sample evidence</div>
      <div class="vc-flag" aria-hidden="true"></div>
    </section>""")


def _angle(s: int) -> float:
    """Score → degrees along the 270° ring (0 at 300, 270 at 850)."""
    return round((max(FLOOR, min(CEIL, s)) - FLOOR) / (CEIL - FLOOR) * 270, 2)


def ring(score_: int, start: int, size: str, center: str = "") -> str:
    """Open 270° ring: faint track, red→yellow→green fill up to the score, checkpoint ticks."""
    ticks = "".join(f'<i class="vc-tick" style="--a:{225 + _angle(t)}deg"></i>' for t in (550, 650, 750))
    return (f'<div class="vc-ring vc-ring-{size}" style="--fill:{_angle(score_)}deg;--fill0:{_angle(start)}deg" '
            f'role="img" aria-label="Credit score {score_} out of 850">'
            f'<div class="vc-ring-track"></div><div class="vc-ring-fill"></div>'
            f'<i class="vc-ring-cap"></i>{ticks}<i class="vc-ring-knob"></i>'
            f'<div class="vc-ring-center">{center}</div></div>')


def compact(r: ScoreResult, key: str) -> None:
    """Small rectangular score tile: ring on the left, 'Your credit score is ___'."""
    prev = st.session_state.get("prev_score")
    with st.container(key=key):
        if r.score is None:
            md(f"""<div class="vc-compact"><div class="vc-compact-text">
                <span>Your credit score</span><b class="vc-compact-wait">Add {r.needed} more to get one</b></div></div>""")
            return
        start = prev if prev is not None else r.score
        delta = (f'<span class="vc-delta">{icon("up", 15, 2.5)}+{r.score - prev}</span>'
                 if prev is not None and r.score != prev else "")
        md(f"""<div class="vc-compact">{ring(r.score, start, "sm", f'<span class="vc-ring-letter">{esc(r.band)}</span>')}
            <div class="vc-compact-text"><span>Your credit score is</span>
              <b><span class="vc-count" style="--from:{start};--to:{r.score}" aria-hidden="true"></span><span class="vc-sr">{r.score}</span></b></div>
            <div class="vc-compact-right">{delta}<span class="vc-band">{esc(r.band_label)}</span></div></div>""")


def evidence_item(eid: str, show_points: bool = True) -> str:
    group, title, th, detail, pts, status, mi, reason = CATALOGUE[eid]
    cls, ic, label = STATUS_CHIP[status]
    note = NOTES.get(eid, detail)
    pts_html = (f'<span class="vc-pts">+{pts}</span>' if status == "verified"
                else '<span class="vc-pts zero">+0</span>')
    sym = mi.split("/")[1].strip(":")
    return f"""<li>
      <span class="vc-tile-sym" aria-hidden="true">{sym}</span>
      <div class="vc-li-main"><div class="vc-li-title">{esc(title)} <span class="vc-th" lang="th">{esc(th)}</span></div>
        <div class="vc-li-sub">{esc(note)}</div>
        <span class="vc-chip {cls}">{icon(ic, 14, 2.25)}{label}</span></div>
      {pts_html if show_points else ''}
    </li>"""


# ── screens ──────────────────────────────────────────────────────────────
def home() -> None:
    p = PERSONAS[st.session_state.persona]
    r = score(st.session_state.evidence)
    if st.session_state.persona == "new":
        md("""<div class="vc-top"><div><h1 class="vc-hello">Welcome to VendorCredit</h1>
            <div class="vc-sub">ยินดีต้อนรับ · Let’s build your first credit score</div></div></div>""")
    else:
        md(f"""<div class="vc-top"><div><h1 class="vc-hello">{_greeting()}, {esc(p['name'])}</h1>
            <div class="vc-sub">{esc(p['kind'])} · <span class="vc-sample">Sample data</span></div></div>
            <div class="vc-avatar" aria-hidden="true">{esc(p['initial'])}</div></div>""")
    compact(r, "compact-home")
    hero(r)
    st.button("Add evidence", type="primary", width="stretch", icon=":material/add:",
              on_click=go, args=("Evidence",), key="cta-add")

    if r.contributions:
        rows = "".join(
            f"""<li><div class="vc-li-main"><div class="vc-li-title">{esc(CATALOGUE[e][7])}</div>
                <div class="vc-li-sub">{esc(CATALOGUE[e][1])}</div></div><span class="vc-pts">+{pts}</span></li>"""
            for e, pts in r.contributions[:3])
        md(f"""<section class="vc-card"><div class="vc-card-head vc-stack"><h2>What’s building your score</h2><div class="vc-th-h" lang="th">ที่มาของคะแนน</div></div>
             <ul class="vc-list">{rows}</ul></section>""")

    pending = [e for e in st.session_state.evidence if CATALOGUE[e][5] != "verified"]
    if pending:
        md(f'<section class="vc-card"><div class="vc-card-head vc-stack"><h2>Needs attention</h2><div class="vc-th-h" lang="th">ต้องแก้ไข</div></div>'
           f'<ul class="vc-list">{"".join(evidence_item(e, False) for e in pending)}</ul></section>')

    missing = [e for e in UPLOADABLE if e not in st.session_state.evidence
               and CATALOGUE[e][5] == "verified"]
    if missing:
        md('<div class="vc-section vc-stack"><h2>Raise your score next</h2><div class="vc-th-h" lang="th">เพิ่มคะแนนของคุณ</div></div>')
        for e in sorted(missing, key=lambda x: -CATALOGUE[x][4])[:3]:
            _row(e, sub=f"Could add up to +{CATALOGUE[e][4]} · {CATALOGUE[e][3]}")


def _row(eid: str, sub: str | None = None) -> None:
    group, title, th, detail, pts, status, mi, reason = CATALOGUE[eid]
    added = eid in st.session_state.evidence
    added_note = ("Not counted · personal transfers are left out" if status == "rejected"
                  else "Added · checking" if status == "checking" else "Added · " + detail)
    with st.container(key=f"row-{eid}-{status}-{sub is not None}"):
        st.button(f"{title}  \n:gray[{added_note if added else (sub or detail)}]", icon=mi, width="stretch",
                  disabled=added, on_click=add_evidence, args=(eid,), key=f"btn-{eid}-{sub is not None}")


def mini_score() -> None:
    """Compact score tile pinned to the top of Evidence, so a judge sees the score move as you tap."""
    compact(score(st.session_state.evidence), "mini")


def evidence() -> None:
    mini_score()
    md("""<h1 class="vc-title">Add evidence</h1>
          <div class="vc-sub">เพิ่มหลักฐาน · Tap a document to add a sample. In a real app you’d
          photograph it or connect your account.</div>""")
    for g in GROUPS:
        ids = [e for e in UPLOADABLE if CATALOGUE[e][0] == g]
        if not ids:
            continue
        md(f'<div class="vc-section vc-stack"><h2>{esc(g)}</h2><div class="vc-th-h" lang="th">{GROUP_TH[g]}</div></div>')
        for e in ids:
            _row(e)

    ev = st.session_state.evidence
    md(f'<div class="vc-section"><h2>Your evidence</h2><span class="vc-th">{len(ev)} added</span></div>')
    if ev:
        md(f'<section class="vc-card"><ul class="vc-list">{"".join(evidence_item(e) for e in reversed(ev))}</ul></section>')
    else:
        md('<section class="vc-card"><div class="vc-note">' + icon("info", 18, 1.75) +
           '<span>Nothing added yet. Start with a bill you pay every month, such as electricity or your phone.'
           '</span></div></section>')


def _report(r: ScoreResult, p: dict) -> bytes:
    lines = ["VENDORCREDIT SCORE REPORT", "Demo with sample documents. Not a real credit report.", "",
             f"Name:     {p['name']}", f"Profile:  {p['kind']}", f"Date:     {date.today().isoformat()}", ""]
    if r.score is None:
        lines += [f"Score:    Not yet scored ({r.needed} more verified item(s) needed)"]
    else:
        lines += [f"Score:    {r.score} / 850  ({r.band_label}, band {r.band})", "", "What built this score:"]
        lines += [f"  +{pts:>3}  {CATALOGUE[e][7]}" for e, pts in r.contributions]
    others = [e for e in st.session_state.evidence if CATALOGUE[e][5] != "verified"]
    if others:
        lines += ["", "Not counted:"] + [f"  {CATALOGUE[e][1]}: {NOTES.get(e, '')}" for e in others]
    lines += ["", "Only summaries are shared. Account numbers and document images stay on your phone."]
    return ("\n".join(lines) + "\n").encode("utf-8")


GROUP_ICON = {"Bills": "receipt_long", "Housing": "home", "Income": "payments", "Collateral": "account_balance"}


def profile() -> None:
    p = PERSONAS[st.session_state.persona]
    ev = st.session_state.evidence
    r = score(ev)
    issued = date.today().strftime("%-d %b %Y")
    not_counted = [e for e in ev if CATALOGUE[e][5] != "verified"]

    md("""<h1 class="vc-title">Your score report</h1>
          <div class="vc-sub">รายงานคะแนนเครดิต · Share it with any bank or lender you choose.</div>""")

    # The report as an object: a navy card you could hand to a lender
    name = "New applicant" if st.session_state.persona == "new" else p["name"]
    if r.score is not None:
        center = f'<span class="vc-ring-num md">{r.score}</span><span class="vc-ring-of">of 850</span>'
        face = ring(r.score, r.score, "md", center)
        band = f'<span class="vc-band">{esc(r.band_label)} · {esc(r.band)}</span>'
    else:
        face = ('<div class="vc-report-empty" aria-hidden="true">'
                f'<span>{r.needed}</span><small>to go</small></div>')
        band = '<span class="vc-band muted">Not yet scored</span>'
    meta = [("Issued", issued if r.score is not None else "Not yet"), ("Verified", str(len(r.counted))), ("Not counted", str(len(not_counted)))]
    meta_html = "".join(f"<div><dt>{k}</dt><dd class='vc-num'>{esc(v)}</dd></div>" for k, v in meta)
    md(f"""
    <section class="vc-report-card" aria-label="Score report card">
      <div class="vc-rc-top"><span>VendorCredit score report</span><span class="vc-sample on-navy">Sample</span></div>
      <div class="vc-rc-main">{face}
        <div class="vc-rc-who"><b>{esc(name)}</b><span>{esc(p['kind']).replace(' · ', '<br>')}</span>{band}</div></div>
      <dl class="vc-rc-meta">{meta_html}</dl>
      <div class="vc-flag" aria-hidden="true"></div>
    </section>""")

    st.download_button("Download score report", data=_report(r, p), type="primary", icon=":material/download:",
                       file_name=f"VendorCredit_score_{st.session_state.persona}.txt", mime="text/plain",
                       width="stretch", disabled=r.score is None, key="dl-report")
    if r.score is None:
        md(f'<div class="vc-note vc-note-flat">{icon("info", 18, 1.75)}<span>Add {r.needed} more verified '
           f'piece{"s" if r.needed != 1 else ""} of evidence to unlock your report.</span></div>')

    # What the report is built from, by type
    rows = []
    for g in GROUPS:
        ids = [e for e in ev if CATALOGUE[e][0] == g]
        ok = [e for e in ids if CATALOGUE[e][5] == "verified"]
        pts = sum(CATALOGUE[e][4] for e in ok)
        if ids:
            sub = f"{len(ok)} verified" + (f" · {len(ids) - len(ok)} not counted" if len(ids) > len(ok) else "")
            right = f'<span class="vc-pts">+{pts}</span>' if ok else '<span class="vc-pts zero">+0</span>'
        else:
            sub, right = "Nothing added yet", '<span class="vc-pts zero">—</span>'
        rows.append(f"""<li><span class="vc-tile-sym sm" aria-hidden="true">{GROUP_ICON[g]}</span>
            <div class="vc-li-main"><div class="vc-li-title">{esc(g)}<span class="vc-th" lang="th">{GROUP_TH[g]}</span></div>
            <div class="vc-li-sub">{sub}</div></div>{right}</li>""")
    md(f"""<section class="vc-card"><div class="vc-card-head vc-stack"><h2>What your report includes</h2>
         <div class="vc-th-h" lang="th">สิ่งที่อยู่ในรายงาน</div></div>
         <ul class="vc-list vc-list-center">{"".join(rows)}</ul></section>""")

    if not_counted:
        md(f"""<section class="vc-card"><div class="vc-card-head vc-stack"><h2>Left out of your score</h2>
             <div class="vc-th-h" lang="th">ไม่นับรวมในคะแนน</div></div>
             <ul class="vc-list vc-list-sm">{"".join(evidence_item(e, False) for e in not_counted)}</ul></section>""")

    md('<section class="vc-card"><div class="vc-note">' + icon("lock", 18, 1.75) +
       '<span><b>Only summaries are shared.</b> Account numbers, names of the people who pay you, and photos of '
       'your documents stay on your phone.</span></div></section>')

    md('<div class="vc-section vc-stack"><h2>Demo person</h2>'
       '<div class="vc-th-h">Switch the sample person for the demo. This resets their evidence.</div></div>')
    choice = st.segmented_control("Demo person", list(PERSONAS), format_func=lambda k: {
        "somchai": "Somchai", "nok": "Nok", "new": "New user"}[k],
        default=st.session_state.persona, key="persona_pick", label_visibility="collapsed")
    if choice and choice != st.session_state.persona:
        set_persona(choice)
        st.rerun()


def report() -> None:
    """Report tab: a preview of every payment behind the score, and the PDF statement."""
    p = PERSONAS[st.session_state.persona]
    ev = st.session_state.evidence
    r = score(ev)
    sections = ledger.build(ev)
    s = ledger.summary(sections)
    md("""<h1 class="vc-title">Your statement</h1>
          <div class="vc-sub">รายการชำระเงิน · Every bill, payment and sale behind your score, as a PDF.</div>""")

    score_line = f"{r.score} · {r.band_label}" if r.score else "Not yet scored"
    period = f"{s['start'].strftime('%-d %b %Y')} – {s['end'].strftime('%-d %b %Y')}" if sections else "No payments yet"
    cells = [("Bills on time", f"{s['bills_on_time']} of {s['bills_total']}" if s["bills_total"] else "—"),
             ("Housing on time", f"{s['housing_on_time']} of {s['housing_total']}" if s["housing_total"] else "—"),
             ("Business sales", thb(s["sales_total"]) if s["sales_total"] else "—"),
             ("Credit score", score_line)]
    grid = "".join(f"<div><dt>{k}</dt><dd class='vc-num'>{esc(v)}</dd></div>" for k, v in cells)
    md(f"""<section class="vc-report-card vc-statement" aria-label="Statement summary">
        <div class="vc-rc-top"><span>Payment statement</span><span class="vc-sample on-navy">Sample</span></div>
        <div class="vc-st-period">{esc(period)}</div>
        <dl class="vc-st-grid">{grid}</dl>
        <div class="vc-flag" aria-hidden="true"></div></section>""")

    name = "New applicant" if st.session_state.persona == "new" else p["name"]
    pdf = build_pdf(name, p["kind"], sections, score_line)
    st.download_button("Download PDF statement", data=pdf, type="primary", icon=":material/picture_as_pdf:",
                       file_name=f"VendorCredit_statement_{st.session_state.persona}.pdf", mime="application/pdf",
                       width="stretch", disabled=not sections, key="dl-statement")
    if not sections:
        md(f'<div class="vc-note vc-note-flat">{icon("info", 18, 1.75)}<span>Add a bill, rent or mortgage payment, '
           f'or your business sales, and they will be listed here.</span></div>')
        return

    _send_to_bank(name)

    chip = {"On time": "verified", "Counted": "verified", "Late": "checking", "Checking": "checking", "Excluded": "rejected"}
    for sec in sections:
        latest = sorted(sec.rows, key=lambda row: row.when, reverse=True)[:3]
        items = "".join(f"""<li><div class="vc-li-main"><div class="vc-li-title">{esc(row.what)}</div>
            <div class="vc-li-sub">{esc(row.when.strftime('%-d %b %Y'))} · {esc(row.payee)}</div></div>
            <div class="vc-st-right"><span class="vc-st-amt vc-num">{thb(row.amount) if row.amount else '—'}</span>
            <span class="vc-chip {chip.get(row.status, 'rejected')}">{esc(row.status)}</span></div></li>""" for row in latest)
        more = len(sec.rows) - len(latest)
        foot = f'<div class="vc-st-more">+ {more} more in the PDF</div>' if more > 0 else ""
        md(f"""<section class="vc-card"><div class="vc-card-head vc-stack"><h2>{esc(sec.title)}</h2>
             <div class="vc-th-h" lang="th">{esc(sec.thai)} · {len(sec.rows)} listed</div></div>
             <ul class="vc-list vc-list-center">{items}</ul>{foot}</section>""")


BANKS = {
    "bbl": ("Bangkok Bank", "ธนาคารกรุงเทพ"),
    "kbank": ("Kasikornbank", "ธนาคารกสิกรไทย"),
    "scb": ("SCB (Siam Commercial Bank)", "ธนาคารไทยพาณิชย์"),
    "ktb": ("Krungthai Bank", "ธนาคารกรุงไทย"),
    "hsbc": ("HSBC", "เอชเอสบีซี"),
    "barclays": ("Barclays", "บาร์เคลย์ส"),
}


def _send(name: str) -> None:
    from datetime import datetime
    key = st.session_state.get("bank_pick")
    if not key:
        return
    sent = st.session_state.setdefault("sent", [])
    ref = f"VC-{datetime.now():%y%m%d}-{len(sent) + 1:03d}{key[:2].upper()}"
    sent.append((key, datetime.now().strftime("%-d %b, %H:%M"), ref))
    st.toast(f"Statement sent to {BANKS[key][0]} · ref {ref}", icon=":material/send:")


def _send_to_bank(name: str) -> None:
    """Share the statement with a partner bank (demo: nothing leaves the app)."""
    with st.container(key="panel-send"):
        md("""<div class="vc-card-head vc-stack"><h2>Send to a bank</h2>
              <div class="vc-th-h" lang="th">ส่งให้ธนาคาร · Partner banks are illustrative for this demo</div></div>""")
        st.selectbox("Bank", list(BANKS), key="bank_pick", index=None, placeholder="Choose a bank",
                     format_func=lambda k: f"{BANKS[k][0]} · {BANKS[k][1]}", label_visibility="collapsed")
        pick = st.session_state.get("bank_pick")
        consent = (f"{BANKS[pick][0]} will receive this statement and your score summary. "
                   if pick else "Pick a bank to see what it will receive. ")
        md(f'<div class="vc-note">{icon("lock", 18, 1.75)}<span>{esc(consent)}No account numbers, customer names '
           f'or document photos are shared. Demo: nothing is actually sent.</span></div>')
        st.button("Send statement", type="primary", icon=":material/send:", width="stretch",
                  disabled=not pick, on_click=_send, args=(name,), key="send-btn")
        sent = st.session_state.get("sent", [])
        if sent:
            rows = "".join(f"""<li><span class="vc-tile-sym sm" aria-hidden="true">account_balance</span>
                <div class="vc-li-main"><div class="vc-li-title">{esc(BANKS[k][0])}</div>
                <div class="vc-li-sub">Sent {esc(t)} · ref {esc(ref)}</div></div>
                <span class="vc-chip verified">{icon("check", 14, 2.25)}Sent</span></li>""" for k, t, ref in reversed(sent))
            md(f'<div class="vc-sent-head">Sent to</div><ul class="vc-list vc-list-center">{rows}</ul>')


def thb(x: float) -> str:
    return f"฿{x:,.0f}"


def set_persona(key: str) -> None:
    st.session_state.persona = key
    st.session_state.evidence = list(PERSONAS[key]["evidence"])
    st.session_state.prev_score = None
    st.session_state.last_added = None
