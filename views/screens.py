"""Home, Evidence, Report, Profile and Settings screens. Score-first. All text via views.i18n.t()."""
from __future__ import annotations

import html
import json
import re
from datetime import date, datetime

import streamlit as st

from views import ledger
from views.i18n import fdate, t, thai, tp, tr_label
from views.report_pdf import build_pdf
from views.score_stub import (CATALOGUE, CEIL, FLOOR, GROUPS, MIN_ITEMS, NOTES, PERSONAS,
                              UPLOADABLE, ScoreResult)
from views.score_stub import score as _score
from views.theme import icon
from views import verify

GROUP_TH = {"Bills": "ค่าบิล", "Housing": "ที่อยู่อาศัย", "Income": "รายได้", "Collateral": "หลักประกัน"}
GROUP_ICON = {"Bills": "receipt_long", "Housing": "home", "Income": "payments", "Collateral": "account_balance"}

STATUS_CHIP = {
    "verified": ("verified", "check", "Verified"),
    "checking": ("checking", "clock", "Checking"),
    "rejected": ("rejected", "x", "Not counted"),
}

BANKS = {
    "bbl": ("Bangkok Bank", "ธนาคารกรุงเทพ"),
    "kbank": ("Kasikornbank", "ธนาคารกสิกรไทย"),
    "scb": ("SCB (Siam Commercial Bank)", "ธนาคารไทยพาณิชย์"),
    "ktb": ("Krungthai Bank", "ธนาคารกรุงไทย"),
    "hsbc": ("HSBC", "เอชเอสบีซี"),
    "barclays": ("Barclays", "บาร์เคลย์ส"),
}


def on_time_map() -> dict[str, float]:
    """Each bill's on-time share from its latest verified proof."""
    out = {}
    for pr in st.session_state.get("proofs", []):
        share = getattr(pr, "on_time_share", None)  # proofs from older sessions lack payment data
        if pr.status == "verified" and pr.eid and share is not None:
            out[pr.eid] = share
    return out


def score(ev: list[str]) -> ScoreResult:
    return _score(ev, on_time_map())


def esc(s) -> str:
    return html.escape(str(s))


def md(markup: str) -> None:
    # Flatten indentation and blank lines so Markdown never reads HTML as a code block
    flat = " ".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(flat, unsafe_allow_html=True)


def sub_th(thai_text: str) -> str:
    """Thai subtitle under an English heading; hidden when the whole app is already Thai."""
    return "" if thai() else f'<div class="vc-th-h" lang="th">{thai_text}</div>'


def lead(thai_text: str, english: str) -> str:
    """'ไทย · English' sub-line in English mode; just the Thai sentence in Thai mode."""
    return t(english) if thai() else f"{thai_text} · {english}"


def bank(k: str) -> str:
    return BANKS[k][1] if thai() else BANKS[k][0]


def title_of(eid: str) -> str:
    return CATALOGUE[eid][2] if thai() else CATALOGUE[eid][1]


def band_text(r: ScoreResult) -> str:
    return t(r.band_label) if r.band_label else ""


def thb(x: float) -> str:
    return f"฿{x:,.0f}"


def _pct(s: int) -> float:
    return round((s - FLOOR) / (CEIL - FLOOR) * 100, 2)


def person_name(p: dict) -> str:
    return t("New applicant") if st.session_state.persona == "new" else t(p["name"])  # demo0N: first names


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
    title, status = title_of(eid), CATALOGUE[eid][5]
    if status == "rejected":
        msg = (t("{title}: not counted. Your score stays at {score}.", title=title, score=after.score) if after.score
               else t("{title}: not counted. It doesn’t count toward a score.", title=title))
        st.toast(msg, icon=":material/block:")
    elif status != "verified":
        st.toast(t("{title} added. We’re checking it.", title=title), icon=":material/schedule:")
    elif before is None and after.score is not None:
        st.toast(t("Your first score: {score}", score=after.score), icon=":material/celebration:")
    elif before is None:
        st.toast(t("{title} added. {n} more to go.", title=title, n=after.needed), icon=":material/check_circle:")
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
        <section class="vc-hero" aria-label="{esc(t('Your credit score'))}">
          <div class="vc-hero-top"><span class="vc-hero-label">{t("Your VendorCredit score")}</span></div>
          <div class="vc-empty-score">{tp("Add {n} more piece(s) of evidence to get your first score", r.needed)}</div>
          <div class="vc-hero-foot">{t("Bills, rent or mortgage payments and things you own all count.")}</div>
          <div class="vc-steps" aria-hidden="true">{steps}</div>
          <div class="vc-flag" aria-hidden="true"></div>
        </section>""")
        return
    start = prev if prev is not None else max(FLOOR, r.score - 160)
    delta = ""
    if prev is not None and r.score != prev:
        delta = f'<span class="vc-delta">{icon("up", 16, 2.5)}{t("+{n} just now", n=r.score - prev)}</span>'
    n = len(r.counted)
    center = (f'<span class="vc-ring-label">{t("Credit score")}</span>'
              f'<span class="vc-ring-num"><span class="vc-count" style="--from:{start};--to:{r.score}" aria-hidden="true">'
              f'</span><span class="vc-sr">{r.score}</span></span>'
              f'<span class="vc-ring-of">{t("out of 850")}</span>')
    md(f"""
    <section class="vc-hero" aria-label="{esc(t('Your credit score'))}">
      <div class="vc-hero-top"><span class="vc-hero-label">{t("Your VendorCredit score")}</span>{delta}</div>
      <div class="vc-hero-ring">{ring(r.score, start, "lg", center)}
        <span class="vc-band vc-ring-band">{esc(band_text(r))} · {esc(r.band)}</span></div>
      <div class="vc-hero-foot">{tp("Built from {n} verified piece(s) of sample evidence", n)}</div>
      <div class="vc-flag" aria-hidden="true"></div>
    </section>""")


def _angle(s: int) -> float:
    """Score → degrees along the 270° ring (0 at 300, 270 at 850)."""
    return round((max(FLOOR, min(CEIL, s)) - FLOOR) / (CEIL - FLOOR) * 270, 2)


def ring(score_: int, start: int, size: str, center: str = "") -> str:
    """Open 270° ring: faint track, red→yellow→green fill up to the score, checkpoint ticks."""
    ticks = "".join(f'<i class="vc-tick" style="--a:{225 + _angle(x)}deg"></i>' for x in (550, 650, 750))
    return (f'<div class="vc-ring vc-ring-{size}" style="--fill:{_angle(score_)}deg;--fill0:{_angle(start)}deg" '
            f'role="img" aria-label="{esc(t("Credit score"))} {score_} / 850">'
            f'<div class="vc-ring-track"></div><div class="vc-ring-fill"></div>'
            f'<i class="vc-ring-cap"></i>{ticks}<i class="vc-ring-knob"></i>'
            f'<div class="vc-ring-center">{center}</div></div>')


def compact(r: ScoreResult, key: str) -> None:
    """Small rectangular score tile: ring on the left, 'Your credit score is ___'."""
    prev = st.session_state.get("prev_score")
    with st.container(key=key):
        if r.score is None:
            md(f"""<div class="vc-compact"><div class="vc-compact-text">
                <span>{t("Your credit score")}</span><b class="vc-compact-wait">{t("Add {n} more to get one", n=r.needed)}</b></div></div>""")
            return
        start = prev if prev is not None else r.score
        delta = (f'<span class="vc-delta">{icon("up", 15, 2.5)}+{r.score - prev}</span>'
                 if prev is not None and r.score != prev else "")
        md(f"""<div class="vc-compact">{ring(r.score, start, "sm", f'<span class="vc-ring-letter">{esc(r.band)}</span>')}
            <div class="vc-compact-text"><span>{t("Your credit score is")}</span>
              <b><span class="vc-count" style="--from:{start};--to:{r.score}" aria-hidden="true"></span><span class="vc-sr">{r.score}</span></b></div>
            <div class="vc-compact-right">{delta}<span class="vc-band">{esc(band_text(r))}</span></div></div>""")


def evidence_item(eid: str, show_points: bool = True) -> str:
    group, title, th, detail, pts, status, mi, reason = CATALOGUE[eid]
    cls, ic, label = STATUS_CHIP[status]
    note = t(NOTES.get(eid, detail))
    pts_html = (f'<span class="vc-pts">+{pts}</span>' if status == "verified"
                else '<span class="vc-pts zero">+0</span>')
    sym = mi.split("/")[1].strip(":")
    sub = "" if thai() else f' <span class="vc-th" lang="th">{esc(th)}</span>'
    return f"""<li>
      <span class="vc-tile-sym" aria-hidden="true">{sym}</span>
      <div class="vc-li-main"><div class="vc-li-title">{esc(title_of(eid))}{sub}</div>
        <div class="vc-li-sub">{esc(note)}</div>
        <span class="vc-chip {cls}">{icon(ic, 14, 2.25)}{t(label)}</span></div>
      {pts_html if show_points else ''}
    </li>"""


# ── Home ─────────────────────────────────────────────────────────────────
def home() -> None:
    p = PERSONAS[st.session_state.persona]
    r = score(st.session_state.evidence)
    if not p["evidence"] and not st.session_state.evidence and st.session_state.persona == "new":
        md(f"""<div class="vc-top"><div><h1 class="vc-hello">{t("Welcome to VendorCredit")}</h1>
            <div class="vc-sub">{lead("ยินดีต้อนรับ", "Let’s build your first credit score")}</div></div></div>""")
    else:
        md(f"""<div class="vc-top"><div><h1 class="vc-hello">{t("Good morning")}, {esc(t(p['name']))}</h1>
            <div class="vc-sub">{esc(t(p['kind']))} · <span class="vc-sample">{t("Sample data")}</span></div></div>
            <div class="vc-avatar" aria-hidden="true">{esc(p['initial'])}</div></div>""")
    compact(r, "compact-home")
    hero(r)
    st.button(t("Add evidence"), type="primary", width="stretch", icon=":material/add:",
              on_click=go, args=("Evidence",), key="cta-add")

    if r.contributions:
        rows = "".join(
            f"""<li><div class="vc-li-main"><div class="vc-li-title">{esc(t(CATALOGUE[e][7]))}</div>
                <div class="vc-li-sub">{esc(title_of(e))}</div></div><span class="vc-pts">+{pts}</span></li>"""
            for e, pts in r.contributions[:3])
        md(f"""<section class="vc-card"><div class="vc-card-head vc-stack"><h2>{t("What’s building your score")}</h2>{sub_th("ที่มาของคะแนน")}</div>
             <ul class="vc-list">{rows}</ul></section>""")

    pending = [e for e in st.session_state.evidence if CATALOGUE[e][5] != "verified"]
    if pending:
        md(f'<section class="vc-card"><div class="vc-card-head vc-stack"><h2>{t("Needs attention")}</h2>{sub_th("ต้องแก้ไข")}</div>'
           f'<ul class="vc-list">{"".join(evidence_item(e, False) for e in pending)}</ul></section>')

    missing = [e for e in UPLOADABLE if e not in st.session_state.evidence and CATALOGUE[e][5] == "verified"]
    if missing:
        md(f'<div class="vc-section vc-stack"><h2>{t("Raise your score next")}</h2>{sub_th("เพิ่มคะแนนของคุณ")}</div>')
        for e in sorted(missing, key=lambda x: -CATALOGUE[x][4])[:3]:
            _row(e, sub=t("Upload proof to add up to +{pts}", pts=CATALOGUE[e][4]))


def _row(eid: str, sub: str | None = None) -> None:
    group, title, th, detail, pts, status, mi, reason = CATALOGUE[eid]
    added = eid in st.session_state.evidence
    added_note = (t("Not counted · personal transfers are left out") if status == "rejected"
                  else t("Added · checking") if status == "checking" else t("Added · {detail}", detail=t(detail)))
    with st.container(key=f"row-{eid}-{status}-{sub is not None}"):
        st.button(f"{title_of(eid)}  \n:gray[{added_note if added else (sub or t(detail))}]", icon=mi, width="stretch",
                  disabled=added, on_click=go, args=("Evidence",), key=f"btn-{eid}-{sub is not None}")


# ── Evidence ─────────────────────────────────────────────────────────────
def mini_score() -> None:
    """Compact score tile pinned to the top of Evidence, so a judge sees the score move as you tap."""
    compact(score(st.session_state.evidence), "mini")


PROOF_HINT = {
    "elec": "Electricity bill PDF from MEA or PEA, 3+ months",
    "water": "Water bill PDF from MWA or PWA, 3+ months",
    "phone": "Postpaid phone bill PDF, 3+ months",
    "rent": "Rent receipts from your landlord, 3+ months",
    "mortgage": "Mortgage or home-loan statement, 3+ months",
    "receipts": "PromptPay history (money in), a bank statement, or link your bank app",
    "suppliers": "PromptPay history (money out to businesses)",
    "transfer": "Found automatically on bank statements",
    "motorbike": "Vehicle registration book (PDF)",
    "gold": "Gold shop receipt (PDF)",
    "land": "Land title deed (Chanote) PDF",
}
LINK_BANKS = ["bbl", "kbank", "scb", "ktb"]


def _proofs() -> list:
    return st.session_state.setdefault("proofs", [])


def _accept(proof) -> None:
    """Record a proof; only verified/checking proofs add evidence. A statement's personal transfers are logged as excluded."""
    _proofs().append(proof)
    if proof.status == "failed" or not proof.eid:
        failed = next((c for c in proof.checks if not c.ok), None)
        st.toast(t("Not counted: {why}", why=t(failed.label) if failed else t("checks failed")), icon=":material/block:")
        return
    if proof.eid in st.session_state.evidence:
        st.toast(t("Already on file: {title}", title=title_of(proof.eid)), icon=":material/info:")
        return
    add_evidence(proof.eid)
    if proof.transfers and "transfer" not in st.session_state.evidence:
        st.session_state.evidence.append("transfer")


def _on_upload() -> None:
    f = st.session_state.get(f"upload_{st.session_state.get('up_n', 0)}")
    if f is None:
        return
    proof = verify.check_pdf(f.getvalue(), f.name, st.session_state.persona)
    if proof.eid == "receipts":
        _route_statement(f.getvalue())
    st.session_state.last_proof = proof
    st.session_state.up_n = st.session_state.get("up_n", 0) + 1  # fresh uploader for the next file
    _accept(proof)


def _approve_link() -> None:
    key = st.session_state.get("link_pick")
    if not key:
        return
    proof = verify.bank_import(key, BANKS[key][0], st.session_state.persona)
    st.session_state.last_proof = proof
    st.session_state.linked = sorted(set(st.session_state.get("linked", [])) | {key})
    st.session_state.link_pick = None
    _accept(proof)


def earned(proof) -> int:
    """Points this proof actually adds: catalogue points × its on-time share (bills)."""
    share = getattr(proof, "on_time_share", None)
    return round(CATALOGUE[proof.eid][4] * (share if share is not None else 1.0))


def _checks_html(proof) -> str:
    rows = "".join(
        f'<li class="{"ok" if c.ok else "bad"}">{icon("check" if c.ok else "x", 15, 2.25)}'
        f'<span><b>{esc(t(c.label))}</b>{(" · " + esc(t(c.detail))) if c.detail and c.label != "Document type" else ""}</span></li>'
        for c in proof.checks)
    return f'<ul class="vc-checks">{rows}</ul>'


def _proof_card(proof) -> str:
    cls = {"verified": "verified", "checking": "checking"}.get(proof.status, "rejected")
    label = {"verified": "Verified", "checking": "Checking"}.get(proof.status, "Not counted")
    what = title_of(proof.eid) if proof.eid else t("Unrecognised document")
    src = (t("Linked: {bank}", bank=bank(proof.source.split(":")[1])) if proof.source.startswith("bank:")
           else t("On file") if proof.source == "on file" else t("Uploaded"))
    pts = (f'<span class="vc-pts">+{earned(proof)}</span>' if proof.status == "verified" and proof.eid
           else '<span class="vc-pts zero">+0</span>')
    return f"""<li><span class="vc-tile-sym sm" aria-hidden="true">{"account_balance" if proof.source.startswith("bank:") else "picture_as_pdf"}</span>
        <div class="vc-li-main"><div class="vc-li-title">{esc(what)}</div>
        <div class="vc-li-sub">{esc(proof.file)} · {esc(src)} · {esc(_when(proof.checked))}</div>
        <span class="vc-chip {cls}">{icon("check" if cls == "verified" else "clock" if cls == "checking" else "x", 14, 2.25)}{t(label)}</span>
        {_checks_html(proof) if proof.status == "failed" else ""}</div>{pts}</li>"""


# ── Rishabh's wage route: statement → classify_mixed_account → payers_to_confirm (src/, his modules) ──
try:
    from src.statement_reader import read_statement as _read_statement  # type: ignore
    from src.mixed_accounts import classify_mixed_account as _classify  # type: ignore
    from src.mixed_accounts import payers_to_confirm as _payers_to_confirm  # type: ignore
    WAGE_ROUTE = True
except Exception:  # not on this branch yet: the card stays hidden
    WAGE_ROUTE = False


def _vendor_id() -> str:
    pid = st.session_state.persona
    return pid.upper() if pid.startswith("demo") else pid


def _run_wage_route() -> None:
    """Re-run Rishabh's classifier with the current declarations and store what the UI needs."""
    stmt = st.session_state.get("stmt")
    if not stmt:
        return
    decl = st.session_state.get("declarations", [])
    income, _exp, _audit, cps, _flags = _classify(stmt["transactions"], decl, as_of=stmt["period_end"])
    rows = income.to_dict("records") if hasattr(income, "to_dict") else list(income)
    wages = sum(float(r.get("amount", 0)) for r in rows if r.get("source_type") == "wage_income")
    st.session_state.wage_state = dict(payers=_payers_to_confirm(cps), counted_wages=wages)


def _route_statement(data: bytes) -> None:
    if not WAGE_ROUTE:
        return
    try:
        res = _read_statement(data, _vendor_id())
    except Exception as exc:  # reader can't parse this layout: say so, don't crash the upload
        st.session_state.stmt_issues = [f"Statement reader: {exc}"]
        return
    st.session_state.stmt_issues = [] if res.trustworthy else list(res.issues)
    st.session_state.stmt = dict(transactions=res.transactions, period_end=res.period_end)
    _run_wage_route()


def _declare(ref: str, role: str, status: str, evidence: str | None) -> None:
    decl = [d for d in st.session_state.get("declarations", []) if d["counterparty_ref"] != ref]
    decl.append(dict(vendor_id=_vendor_id(), counterparty_ref=ref, declared_role=role,
                     verification_status=status, evidence_ref=evidence))
    st.session_state.declarations = decl
    _run_wage_route()


def _answer(ref: str, choice: str) -> None:
    st.session_state.setdefault("payer_answers", {})[ref] = choice
    if choice == "family":
        _declare(ref, "family", "declared", None)


def _on_letter(ref: str) -> None:
    f = st.session_state.get(f"letter_{ref}")
    if f is None:
        return
    proof = verify.check_employer_letter(f.getvalue(), f.name, st.session_state.persona)
    st.session_state.setdefault("letter_results", {})[ref] = proof
    _declare(ref, "employer", "verified" if proof.status == "verified" else "declared", f.name)
    ws = st.session_state.get("wage_state", {})
    if proof.status == "verified" and ws.get("counted_wages", 0) > 0 and "wages" not in st.session_state.evidence:
        _accept(proof)


def _who_pays_panel() -> None:
    issues = st.session_state.get("stmt_issues") or []
    ws = st.session_state.get("wage_state")
    if not WAGE_ROUTE or (not ws and not issues):
        return
    with st.container(key="panel-whopays"):
        md(f'<div class="vc-card-head vc-stack"><h2>{t("Who pays you?")}</h2>{sub_th("ใครจ่ายเงินให้คุณ")}</div>')
        if issues:
            md(f'<div class="vc-result bad"><div class="vc-result-head">{t("We couldn’t fully trust this statement")}</div>'
               f'<ul class="vc-checks">{"".join(f"<li class=bad>{icon(chr(120), 15, 2.25)}<span>{esc(i)}</span></li>" for i in issues)}</ul></div>')
        payers = (ws or {}).get("payers", [])
        answers = st.session_state.get("payer_answers", {})
        for p in payers:
            ref = p["counterparty_ref"]
            since = fdate(date.fromisoformat(str(p["first_seen"])[:10]), with_year=True) if p.get("first_seen") else ""
            q = t("{label} · about {amt} a month since {since}. Is this your employer?",
                  label=t(str(p.get("label", "Regular payer"))), amt=thb(float(p.get("monthly_amount_thb", 0))), since=since)
            with st.container(key=f"payer-{ref}"):
                md(f'<div class="vc-li-title">{esc(q)}</div><div class="vc-li-sub">{t("{n} payments", n=p.get("payments", 0))} · {esc(t(str(p.get("reason", ""))))}</div>')
                ans = answers.get(ref)
                if ans is None:
                    c1, c2, c3 = st.columns(3)
                    c1.button(t("Yes, my employer"), key=f"yes-{ref}", on_click=_answer, args=(ref, "employer"), width="stretch", type="primary")
                    c2.button(t("No, family or friend"), key=f"no-{ref}", on_click=_answer, args=(ref, "family"), width="stretch")
                    c3.button(t("Not sure"), key=f"ns-{ref}", on_click=_answer, args=(ref, "unsure"), width="stretch")
                elif ans == "employer":
                    st.file_uploader(t("Upload a letter from your employer (PDF)"), type=["pdf"], key=f"letter_{ref}",
                                     on_change=_on_letter, args=(ref,))
                    res = st.session_state.get("letter_results", {}).get(ref)
                    if res is not None:
                        ok = res.status == "verified"
                        md(f'<div class="vc-result {"ok" if ok else "bad"}"><div class="vc-result-head">'
                           f'{t("Employer confirmed. This pay now counts.") if ok else t("Not confirmed yet. It won’t count until the letter passes.")}</div>{_checks_html(res)}</div>')
                    md(f'<div class="vc-note">{icon("info", 18, 1.75)}<span>{t("Demo check: the letter must be a readable PDF with your name and words like employer, salary or wage.")}</span></div>')
                else:
                    md(f'<div class="vc-note">{icon("info", 18, 1.75)}<span>'
                       f'{t("Marked as family or a friend. This money won’t count as income.") if ans == "family" else t("No answer saved. This pay stays held back.")}</span></div>')
        counted = (ws or {}).get("counted_wages", 0)
        if counted:
            md(f'<div class="vc-result ok"><div class="vc-result-head">{icon("check", 16, 2.25)} {t("{amt} of wages now count as income", amt=thb(counted))}</div></div>')
        elif payers:
            md(f'<div class="vc-note">{icon("lock", 18, 1.75)}<span>{t("Regular pay only counts once you confirm the employer. This stops friends sending money and calling it salary.")}</span></div>')


def _on_pp_upload(direction: str) -> None:
    key = f"pp_{direction}_{st.session_state.get('pp_n', 0)}"
    f = st.session_state.get(key)
    if f is None:
        return
    data = f.getvalue()
    proof, summ = verify.check_promptpay(data, f.name, st.session_state.persona, direction)
    _route_statement(data)
    st.session_state.setdefault("pp_results", {})[direction] = (proof, summ)
    st.session_state.pp_n = st.session_state.get("pp_n", 0) + 1
    _accept(proof)


def _flow_slot(direction: str, title: str, thai_title: str, explain: str, sym: str) -> None:
    res = st.session_state.get("pp_results", {}).get(direction)
    with st.container(key=f"flow-{direction}"):
        md(f"""<div class="vc-flow-head"><span class="vc-tile-sym sm" aria-hidden="true">{sym}</span>
            <div><div class="vc-li-title">{t(title)}</div><div class="vc-li-sub">{esc(lead(thai_title, explain) if not thai() else t(explain))}</div></div></div>""")
        st.file_uploader(t(title), type=["pdf"], key=f"pp_{direction}_{st.session_state.get('pp_n', 0)}",
                         on_change=_on_pp_upload, args=(direction,), label_visibility="collapsed")
        if res:
            proof, summ = res
            ok = proof.status == "verified"
            if summ and ok:
                head = (t("{n} payments from customers · {amt} over {m} months", n=len(summ.counted), amt=thb(summ.total), m=summ.months)
                        if direction == "in" else
                        t("{n} payments to businesses · {amt} over {m} months", n=len(summ.counted), amt=thb(summ.total), m=summ.months))
                aside = summ.personal + summ.wages + summ.other
                extra = (f'<div class="vc-li-sub">{t("{n} other payments set aside (family, own accounts, wages, bills, shopping)", n=aside)}</div>'
                         if aside else "")
                md(f'<div class="vc-result ok"><div class="vc-result-head">{icon("check", 16, 2.25)} {esc(head)}</div>{extra}</div>')
            else:
                md(f'<div class="vc-result bad"><div class="vc-result-head">{t("Not counted. Fix the item marked ✗ and upload again.")}</div>{_checks_html(proof)}</div>')


def _promptpay_panel() -> None:
    with st.container(key="panel-promptpay"):
        md(f"""<div class="vc-card-head vc-stack"><h2>{t("PromptPay history")}</h2>{sub_th("ประวัติพร้อมเพย์")}</div>
            <div class="vc-li-sub">{t("In your bank or PromptPay app, export your transaction history as a PDF (the last 3–6 months), then add it below. You can use the same file in both.")}</div>""")
        _flow_slot("in", "Money in · from customers", "เงินเข้าจากลูกค้า",
                   "Counts as business sales", "call_received")
        _flow_slot("out", "Money out · to businesses", "เงินออกให้ร้านค้า",
                   "Stock, supplies and other shops you pay", "call_made")


def evidence() -> None:
    mini_score()
    md(f"""<h1 class="vc-title">{t("Add evidence")}</h1>
          <div class="vc-sub">{lead("เพิ่มหลักฐาน", "Upload a PDF or link your bank. Only documents that pass the checks count toward your score.")}</div>""")

    with st.container(key="panel-upload"):
        md(f'<div class="vc-card-head vc-stack"><h2>{t("Upload a document")}</h2>{sub_th("อัปโหลดเอกสาร")}</div>')
        st.file_uploader(t("PDF of a bill, statement, receipt or ownership document"), type=["pdf"],
                         key=f"upload_{st.session_state.get('up_n', 0)}", on_change=_on_upload)
        last = st.session_state.get("last_proof")
        if last is not None and last.source == "upload":
            ok = last.status != "failed" and not (last.status == "verified" and last.eid and earned(last) == 0)
            zero_why = ("unpaid" if any(pm.paid is None for pm in getattr(last, "payments", [])) else "paid late")
            head = (t("{title} checked: it’s real, but {why}, so it earns no points yet", title=title_of(last.eid), why=t(zero_why))
                    if last.status == "verified" and last.eid and earned(last) == 0
                    else t("{title} verified · +{pts}", title=title_of(last.eid), pts=earned(last)) if last.status == "verified"
                    else t("{title} received · we’re checking it", title=title_of(last.eid)) if ok
                    else t("Not counted. Fix the item marked ✗ and upload again."))
            md(f'<div class="vc-result {"ok" if ok else "bad"}"><div class="vc-result-head">{esc(head)}</div>'
               f'{_checks_html(last)}</div>')
        md(f'<div class="vc-note">{icon("lock", 18, 1.75)}<span>{t("Checks run on this phone: document type, your name, who issued it, and the months it covers. Demo checks, not bank-grade verification.")}</span></div>')

    _promptpay_panel()
    _who_pays_panel()

    with st.container(key="panel-link"):
        md(f'<div class="vc-card-head vc-stack"><h2>{t("Link a bank app")}</h2>{sub_th("เชื่อมแอปธนาคาร")}</div>')
        linked = st.session_state.get("linked", [])
        st.segmented_control("Bank app", LINK_BANKS, key="link_pick", format_func=lambda k: bank(k).split(" (")[0],
                             label_visibility="collapsed")
        pick = st.session_state.get("link_pick")
        if pick:
            md(f"""<div class="vc-consent"><b>{esc(t("{bank} will share, read-only:", bank=bank(pick)))}</b>
                <ul><li>{t("6 months of account statements")}</li><li>{t("Incoming and outgoing payments, with dates")}</li></ul>
                <span>{t("VendorCredit can’t move money or see your password. You can revoke this in Settings.")}</span></div>""")
            st.button(t("Allow read-only access"), type="primary", icon=":material/verified_user:", width="stretch",
                      on_click=_approve_link, key="link-approve")
        md(f'<div class="vc-note">{icon("info", 18, 1.75)}<span>'
           + (t("Linked: {banks}. ", banks=", ".join(bank(k) for k in linked)) if linked else "")
           + f'{t("Demo: no real bank connection.")}</span></div>')

    for g in GROUPS:
        ids = [e for e in UPLOADABLE if CATALOGUE[e][0] == g]
        if not ids:
            continue
        md(f'<div class="vc-section vc-stack"><h2>{t(g)}</h2>{sub_th(GROUP_TH[g])}</div>')
        items = []
        for e in ids:
            proof = next((pr for pr in reversed(_proofs()) if pr.eid == e and pr.status != "failed"), None)
            have = e in st.session_state.evidence
            status = CATALOGUE[e][5]
            if have and proof:
                sub = t("Proof: {file}", file=proof.file)
                if getattr(proof, "payments", None):
                    ot = sum(pm.on_time for pm in proof.payments)
                    sub += " · " + t("{a} of {b} paid on time", a=ot, b=len(proof.payments))
                right = (f'<span class="vc-chip verified">{icon("check", 14, 2.25)}{t("Verified")}</span>' if status == "verified"
                         else f'<span class="vc-chip checking">{icon("clock", 14, 2.25)}{t("Checking")}</span>' if status == "checking"
                         else f'<span class="vc-chip rejected">{icon("x", 14, 2.25)}{t("Not counted")}</span>')
            elif have:
                sub = t(NOTES.get(e, CATALOGUE[e][3]))
                right = f'<span class="vc-chip rejected">{icon("x", 14, 2.25)}{t("Not counted")}</span>'
            else:
                sub = t("Needs proof: {hint}", hint=t(PROOF_HINT.get(e, "")))
                right = f'<span class="vc-pts zero">+{CATALOGUE[e][4]}</span>'
            sym = CATALOGUE[e][6].split("/")[1].strip(":")
            items.append(f"""<li><span class="vc-tile-sym sm" aria-hidden="true">{sym}</span>
                <div class="vc-li-main"><div class="vc-li-title">{esc(title_of(e))}</div>
                <div class="vc-li-sub">{esc(sub)}</div></div>{right}</li>""")
        md(f'<section class="vc-card vc-card-tight"><ul class="vc-list vc-list-center">{"".join(items)}</ul></section>')

    proofs = _proofs()
    md(f'<div class="vc-section"><h2>{t("Your uploads")}</h2><span class="vc-th">{t("{n} checked", n=len(proofs))}</span></div>')
    if proofs:
        md(f'<section class="vc-card"><ul class="vc-list">{"".join(_proof_card(pr) for pr in reversed(proofs))}</ul></section>')
    else:
        md('<section class="vc-card"><div class="vc-note">' + icon("info", 18, 1.75) +
           f'<span>{t("Nothing uploaded yet. Start with a bill you pay every month, such as electricity or your phone.")}</span></div></section>')


# ── Profile ──────────────────────────────────────────────────────────────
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


def profile() -> None:
    p = PERSONAS[st.session_state.persona]
    ev = st.session_state.evidence
    r = score(ev)
    not_counted = [e for e in ev if CATALOGUE[e][5] != "verified"]

    md(f"""<h1 class="vc-title">{t("Your score report")}</h1>
          <div class="vc-sub">{lead("รายงานคะแนนเครดิต", "Share it with any bank or lender you choose.")}</div>""")

    if r.score is not None:
        center = f'<span class="vc-ring-num md">{r.score}</span><span class="vc-ring-of">{t("of 850")}</span>'
        face = ring(r.score, r.score, "md", center)
        band = f'<span class="vc-band">{esc(band_text(r))} · {esc(r.band)}</span>'
    else:
        face = ('<div class="vc-report-empty" aria-hidden="true">'
                f'<span>{r.needed}</span><small>{t("to go")}</small></div>')
        band = f'<span class="vc-band muted">{t("Not yet scored")}</span>'
    meta = [(t("Issued"), fdate(date.today()) if r.score is not None else t("Not yet")),
            (t("Verified"), str(len(r.counted))), (t("Not counted"), str(len(not_counted)))]
    meta_html = "".join(f"<div><dt>{k}</dt><dd class='vc-num'>{esc(v)}</dd></div>" for k, v in meta)
    md(f"""
    <section class="vc-report-card" aria-label="{esc(t('VendorCredit score report'))}">
      <div class="vc-rc-top"><span>{t("VendorCredit score report")}</span><span class="vc-sample on-navy">{t("Sample")}</span></div>
      <div class="vc-rc-main">{face}
        <div class="vc-rc-who"><b>{esc(person_name(p))}</b><span>{esc(t(p['kind'])).replace(' · ', '<br>')}</span>{band}</div></div>
      <dl class="vc-rc-meta">{meta_html}</dl>
      <div class="vc-flag" aria-hidden="true"></div>
    </section>""")

    st.download_button(t("Download score report"), data=_report(r, p), type="primary", icon=":material/download:",
                       file_name=f"VendorCredit_score_{st.session_state.persona}.txt", mime="text/plain",
                       width="stretch", disabled=r.score is None, key="dl-report")
    if r.score is None:
        md(f'<div class="vc-note vc-note-flat">{icon("info", 18, 1.75)}<span>'
           f'{tp("Add {n} more verified piece(s) of evidence to unlock your report.", r.needed)}</span></div>')

    rows = []
    for g in GROUPS:
        ids = [e for e in ev if CATALOGUE[e][0] == g]
        ok = [e for e in ids if CATALOGUE[e][5] == "verified"]
        pts = sum(CATALOGUE[e][4] for e in ok)
        if ids:
            sub = t("{n} verified", n=len(ok)) + (t(" · {n} not counted", n=len(ids) - len(ok)) if len(ids) > len(ok) else "")
            right = f'<span class="vc-pts">+{pts}</span>' if ok else '<span class="vc-pts zero">+0</span>'
        else:
            sub, right = t("Nothing added yet"), '<span class="vc-pts zero">—</span>'
        th_line = "" if thai() else f'<span class="vc-th" lang="th">{GROUP_TH[g]}</span>'
        rows.append(f"""<li><span class="vc-tile-sym sm" aria-hidden="true">{GROUP_ICON[g]}</span>
            <div class="vc-li-main"><div class="vc-li-title">{esc(t(g))}{th_line}</div>
            <div class="vc-li-sub">{sub}</div></div>{right}</li>""")
    md(f"""<section class="vc-card"><div class="vc-card-head vc-stack"><h2>{t("What your report includes")}</h2>
         {sub_th("สิ่งที่อยู่ในรายงาน")}</div>
         <ul class="vc-list vc-list-center">{"".join(rows)}</ul></section>""")

    if not_counted:
        md(f"""<section class="vc-card"><div class="vc-card-head vc-stack"><h2>{t("Left out of your score")}</h2>
             {sub_th("ไม่นับรวมในคะแนน")}</div>
             <ul class="vc-list vc-list-sm">{"".join(evidence_item(e, False) for e in not_counted)}</ul></section>""")

    md('<section class="vc-card"><div class="vc-note">' + icon("lock", 18, 1.75) +
       f'<span><b>{t("Only summaries are shared.")}</b> '
       f'{t("Account numbers, names of the people who pay you, and photos of your documents stay on your phone.")}</span></div></section>')

    md(f'<div class="vc-section vc-stack"><h2>{t("Demo person")}</h2>'
       f'<div class="vc-th-h">{t("Switch the sample person for the demo. This resets their evidence.")}</div></div>')
    choice = st.segmented_control("Demo person", list(PERSONAS), format_func=lambda k: {
        "somchai": t("Somchai"), "nok": t("Nok"), "new": t("New user"),
        "demo01": "Mali", "demo02": "Niran", "demo03": "Pim"}[k],
        default=st.session_state.persona, key="persona_pick", label_visibility="collapsed")
    if choice and choice != st.session_state.persona:
        set_persona(choice)
        st.rerun()


# ── Report ───────────────────────────────────────────────────────────────
def report() -> None:
    """Report tab: a preview of every payment behind the score, and the PDF statement."""
    p = PERSONAS[st.session_state.persona]
    ev = st.session_state.evidence
    r = score(ev)
    sections = ledger.build(ev, st.session_state.get("proofs", []))
    s = ledger.summary(sections)
    md(f"""<h1 class="vc-title">{t("Your statement")}</h1>
          <div class="vc-sub">{lead("รายการชำระเงิน", "Every bill, payment and sale behind your score, as a PDF.")}</div>""")

    score_line = f"{r.score} · {band_text(r)}" if r.score else t("Not yet scored")
    period = f"{fdate(s['start'])} – {fdate(s['end'])}" if sections else t("No payments yet")
    cells = [(t("Bills on time"), t("{a} of {b}", a=s["bills_on_time"], b=s["bills_total"]) if s["bills_total"] else "—"),
             (t("Housing on time"), t("{a} of {b}", a=s["housing_on_time"], b=s["housing_total"]) if s["housing_total"] else "—"),
             (t("Business sales"), thb(s["sales_total"]) if s["sales_total"] else "—"),
             (t("Credit score"), score_line)]
    grid = "".join(f"<div><dt>{k}</dt><dd class='vc-num'>{esc(v)}</dd></div>" for k, v in cells)
    md(f"""<section class="vc-report-card vc-statement" aria-label="{esc(t('Payment statement'))}">
        <div class="vc-rc-top"><span>{t("Payment statement")}</span><span class="vc-sample on-navy">{t("Sample")}</span></div>
        <div class="vc-st-period">{esc(period)}</div>
        <dl class="vc-st-grid">{grid}</dl>
        <div class="vc-flag" aria-hidden="true"></div></section>""")

    pdf = build_pdf(p["name"] if st.session_state.persona != "new" else "New applicant", p["kind"], sections,
                    f"{r.score} · {r.band_label}" if r.score else "Not yet scored")
    st.download_button(t("Download PDF statement"), data=pdf, type="primary", icon=":material/picture_as_pdf:",
                       file_name=f"VendorCredit_statement_{st.session_state.persona}.pdf", mime="application/pdf",
                       width="stretch", disabled=not sections, key="dl-statement")
    if not sections:
        md(f'<div class="vc-note vc-note-flat">{icon("info", 18, 1.75)}<span>'
           f'{t("Add a bill, rent or mortgage payment, or your business sales, and they will be listed here.")}</span></div>')
        return

    _send_to_bank()

    chip = {"On time": "verified", "Counted": "verified", "Late": "checking", "Checking": "checking", "Excluded": "rejected"}
    for sec in sections:
        latest = sorted(sec.rows, key=lambda row: row.when, reverse=True)[:3]
        items = "".join(f"""<li><div class="vc-li-main"><div class="vc-li-title">{esc(tr_label(row.what))}</div>
            <div class="vc-li-sub">{esc(fdate(row.when))} · {esc(t(row.payee))}</div></div>
            <div class="vc-st-right"><span class="vc-st-amt vc-num">{thb(row.amount) if row.amount else '—'}</span>
            <span class="vc-chip {chip.get(row.status, 'rejected')}">{esc(t(row.status))}</span></div></li>""" for row in latest)
        more = len(sec.rows) - len(latest)
        foot = f'<div class="vc-st-more">{t("+ {n} more in the PDF", n=more)}</div>' if more > 0 else ""
        head_sub = t("{n} listed", n=len(sec.rows)) if thai() else f"{sec.thai} · {len(sec.rows)} listed"
        md(f"""<section class="vc-card"><div class="vc-card-head vc-stack"><h2>{esc(sec.thai if thai() else sec.title)}</h2>
             <div class="vc-th-h" lang="th">{esc(head_sub)}</div></div>
             <ul class="vc-list vc-list-center">{items}</ul>{foot}</section>""")


def _send() -> None:
    key = st.session_state.get("bank_pick")
    if not key:
        return
    sent = st.session_state.setdefault("sent", [])
    ref = f"VC-{datetime.now():%y%m%d}-{len(sent) + 1:03d}{key[:2].upper()}"
    sent.append((key, datetime.now(), ref))
    st.toast(t("Statement sent to {bank} · ref {ref}", bank=bank(key), ref=ref), icon=":material/send:")


def _when(dt) -> str:
    if not isinstance(dt, datetime):  # older sessions stored a preformatted string
        return str(dt)
    return f"{fdate(dt.date(), with_year=False)}, {dt:%H:%M}"


def _send_to_bank() -> None:
    """Share the statement with a partner bank (demo: nothing leaves the app)."""
    with st.container(key="panel-send"):
        md(f"""<div class="vc-card-head vc-stack"><h2>{t("Send to a bank")}</h2>
              <div class="vc-th-h" lang="th">{lead("ส่งให้ธนาคาร", "Partner banks are illustrative for this demo")}</div></div>""")
        st.selectbox("Bank", list(BANKS), key="bank_pick", index=None, placeholder=t("Choose a bank"),
                     format_func=lambda k: BANKS[k][1] if thai() else f"{BANKS[k][0]} · {BANKS[k][1]}",
                     label_visibility="collapsed")
        pick = st.session_state.get("bank_pick")
        consent = (t("{bank} will receive this statement and your score summary. ", bank=bank(pick)) if pick
                   else t("Pick a bank to see what it will receive. "))
        md(f'<div class="vc-note">{icon("lock", 18, 1.75)}<span>{esc(consent)}'
           f'{t("No account numbers, customer names or document photos are shared. Demo: nothing is actually sent.")}</span></div>')
        st.button(t("Send statement"), type="primary", icon=":material/send:", width="stretch",
                  disabled=not pick, on_click=_send, key="send-btn")
        sent = st.session_state.get("sent", [])
        if sent:
            rows = "".join(f"""<li><span class="vc-tile-sym sm" aria-hidden="true">account_balance</span>
                <div class="vc-li-main"><div class="vc-li-title">{esc(bank(k))}</div>
                <div class="vc-li-sub">{esc(t("Sent {t} · ref {ref}", t=_when(when), ref=ref))}</div></div>
                <span class="vc-chip verified">{icon("check", 14, 2.25)}{t("Sent")}</span></li>""" for k, when, ref in reversed(sent))
            md(f'<div class="vc-sent-head">{t("Sent to")}</div><ul class="vc-list vc-list-center">{rows}</ul>')


# ── Settings ─────────────────────────────────────────────────────────────
def _link_promptpay() -> None:
    raw = re.sub(r"\D", "", st.session_state.get("pp_input", ""))
    if len(raw) == 10 and raw.startswith("0"):
        st.session_state.promptpay = raw
        st.session_state.pp_error = False
        st.toast(t("PromptPay linked"), icon=":material/link:")
    else:
        st.session_state.pp_error = True


def _unlink_promptpay() -> None:
    st.session_state.promptpay = None
    st.toast(t("PromptPay unlinked"), icon=":material/link_off:")


def _revoke(i: int) -> None:
    sent = st.session_state.get("sent", [])
    if 0 <= i < len(sent):
        k = sent.pop(i)[0]
        st.toast(t("Access revoked for {bank}", bank=bank(k)), icon=":material/block:")


def _unlink_bank(k: str) -> None:
    st.session_state.linked = [b for b in st.session_state.get("linked", []) if b != k]
    st.toast(t("Access revoked for {bank}", bank=bank(k)), icon=":material/link_off:")


def _delete_all() -> None:
    for k in ("sent", "promptpay", "proofs", "linked", "last_proof"):
        st.session_state.pop(k, None)
    st.session_state.evidence = []
    st.session_state.persona = "new"
    st.session_state.prev_score = None
    st.session_state.confirm_delete = False
    st.toast(t("Your data was deleted"), icon=":material/delete:")


def _sign_out() -> None:
    st.session_state.signed_out = True


def _sign_in() -> None:
    st.session_state.signed_out = False
    st.session_state.tab = "Home"


def _set_lang() -> None:
    st.session_state.lang = st.session_state.lang_pick or st.session_state.get("lang", "en")


def _panel_head(title: str, thai_title: str, note: str = "") -> None:
    sub = t(note) if thai() else (f"{thai_title} · {note}" if note else thai_title)
    md(f'<div class="vc-card-head vc-stack"><h2>{t(title)}</h2><div class="vc-th-h">{esc(sub)}</div></div>')


def settings() -> None:
    md(f"""<h1 class="vc-title">{t("Settings")}</h1>""")

    with st.container(key="panel-lang"):
        _panel_head("Language", "ภาษา", "Choose the app language.")
        st.segmented_control("Language", ["en", "th"], key="lang_pick", default=st.session_state.get("lang", "en"),
                             format_func=lambda k: {"en": "English", "th": "ไทย"}[k],
                             on_change=_set_lang, label_visibility="collapsed")

    with st.container(key="panel-pp"):
        _panel_head("PromptPay", "พร้อมเพย์", "Link your PromptPay so sales can be read automatically.")
        num = st.session_state.get("promptpay")
        if num:
            md(f"""<ul class="vc-list vc-list-center"><li><span class="vc-tile-sym sm" aria-hidden="true">qr_code_2</span>
                <div class="vc-li-main"><div class="vc-li-title">{num[:2]}x-xxx-{num[-4:]}</div>
                <div class="vc-li-sub">{t("Demo: no real account is connected.")}</div></div>
                <span class="vc-chip verified">{icon("check", 14, 2.25)}{t("Linked")}</span></li></ul>""")
            st.button(t("Unlink"), on_click=_unlink_promptpay, width="stretch", key="pp-unlink")
            st.button(t("Upload PromptPay history"), icon=":material/upload_file:", width="stretch", key="pp-go2",
                      on_click=go, args=("Evidence",))
        else:
            st.text_input(t("Mobile number linked to PromptPay"), key="pp_input", placeholder="08x-xxx-xxxx",
                          max_chars=12)
            if st.session_state.get("pp_error"):
                md(f'<div class="vc-field-error">{t("Enter a 10-digit mobile number starting with 0.")}</div>')
            st.button(t("Link PromptPay"), type="primary", icon=":material/link:", on_click=_link_promptpay,
                      width="stretch", key="pp-link")
            st.button(t("Upload PromptPay history"), icon=":material/upload_file:", width="stretch", key="pp-go",
                      on_click=go, args=("Evidence",))
            md(f'<div class="vc-note">{icon("info", 18, 1.75)}<span>{t("Demo: no real account is connected.")}</span></div>')

    with st.container(key="panel-banks"):
        _panel_head("Banks with access", "ธนาคารที่เข้าถึงข้อมูล")
        sent = st.session_state.get("sent", [])
        for k in st.session_state.get("linked", []):
            c1, c2 = st.columns([3, 1.3], vertical_alignment="center")
            with c1:
                md(f'<div class="vc-li-title">{esc(bank(k))}</div><div class="vc-li-sub">{t("Bank app linked · read-only")}</div>')
            with c2:
                st.button(t("Unlink"), key=f"unlink-{k}", on_click=_unlink_bank, args=(k,), width="stretch")
        if not sent and not st.session_state.get("linked"):
            md(f'<div class="vc-note">{icon("info", 18, 1.75)}<span>{t("You haven’t shared your statement with a bank yet.")}</span></div>')
        for i, (k, when, ref) in enumerate(sent):
            c1, c2 = st.columns([3, 1.3], vertical_alignment="center")
            with c1:
                md(f'<div class="vc-li-title">{esc(bank(k))}</div>'
                   f'<div class="vc-li-sub">{esc(t("Sent {t} · ref {ref}", t=_when(when), ref=ref))}</div>')
            with c2:
                st.button(t("Revoke"), key=f"revoke-{i}-{ref}", on_click=_revoke, args=(i,), width="stretch")

    with st.container(key="panel-notify"):
        _panel_head("Notifications", "การแจ้งเตือน")
        st.toggle(t("Bill reminders"), value=True, key="n_bills", help=t("A nudge 3 days before a bill is due."))
        st.toggle(t("Score changes"), value=True, key="n_score", help=t("When new evidence moves your score."))

    with st.container(key="panel-data"):
        _panel_head("Your data", "ข้อมูลของคุณ",
                    "Under Thailand’s PDPA you can see, download and delete what we hold about you.")
        export = {"persona": st.session_state.persona, "evidence": st.session_state.evidence,
                  "promptpay_linked": bool(st.session_state.get("promptpay")),
                  "shared_with": [BANKS[k][0] for k, _, _ in st.session_state.get("sent", [])],
                  "language": st.session_state.get("lang", "en"),
                  "bill_payments": verify.bill_rows(st.session_state.get("proofs", []), st.session_state.persona),
                  "note": "Sample data from the VendorCredit demo"}
        st.download_button(t("Download my data"), data=json.dumps(export, ensure_ascii=False, indent=2).encode("utf-8"),
                           file_name="VendorCredit_my_data.json", mime="application/json", icon=":material/download:",
                           width="stretch", key="dl-mydata")
        if st.session_state.get("confirm_delete"):
            md(f'<div class="vc-field-error">{t("This removes all your evidence and shares. It can’t be undone.")}</div>')
            c1, c2 = st.columns(2)
            with c1:
                st.button(t("Cancel"), width="stretch", key="del-cancel",
                          on_click=lambda: st.session_state.update(confirm_delete=False))
            with c2:
                st.button(t("Yes, delete everything"), width="stretch", key="del-yes", on_click=_delete_all)
        else:
            with st.container(key="danger-delete"):
                st.button(t("Delete my data"), icon=":material/delete:", width="stretch", key="del-ask",
                          on_click=lambda: st.session_state.update(confirm_delete=True))

    with st.container(key="panel-help"):
        _panel_head("Help & about", "ช่วยเหลือและเกี่ยวกับ")
        md(f'<div class="vc-note">{icon("info", 18, 1.75)}<span>{t("VendorCredit 0.9 · hackathon demo with sample data only.")} '
           f'{t("Built by The Claudians of the Galaxy for the TSIN × OpenAI Codex Hackathon.")}</span></div>')

    with st.container(key="danger-signout"):
        st.button(t("Sign out"), icon=":material/logout:", width="stretch", on_click=_sign_out, key="sign-out")


def signed_out() -> None:
    md(f"""<section class="vc-signed-out">
        <div class="vc-so-mark" aria-hidden="true">{icon("lock", 30, 2)}</div>
        <h1 class="vc-title">{t("You’re signed out")}</h1>
        <div class="vc-sub">{t("Your evidence stays on this phone until you sign in again.")}</div></section>""")
    st.button(t("Sign in again"), type="primary", icon=":material/login:", width="stretch", on_click=_sign_in, key="sign-in")
    md(f'<div class="vc-note vc-note-flat" style="justify-content:center">{t("Demo: no password is needed.")}</div>')


def set_persona(key: str) -> None:
    st.session_state.persona = key
    st.session_state.evidence = list(PERSONAS[key]["evidence"])
    st.session_state.proofs = [verify.on_file(e, CATALOGUE[e][5]) for e in PERSONAS[key]["evidence"]]
    st.session_state.last_proof = None
    for k in ("stmt", "stmt_issues", "wage_state", "declarations", "payer_answers", "letter_results"):
        st.session_state.pop(k, None)
    st.session_state.prev_score = None
    st.session_state.last_added = None
