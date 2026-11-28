"""Adi's merchant screens backed by the current document assessment."""
from __future__ import annotations

from datetime import date
from pathlib import Path

import streamlit as st

from src.merchant_profile import assess_profile
from views import ledger, screens
from views.i18n import fdate, t, thai
from views.report_pdf import build_pdf, format_baht
from views.verify import HOLDERS

PROFILE_IDS = ("demo01", "demo02", "demo03")
PACKS = Path(__file__).resolve().parents[1] / "data" / "live-demo"
BANK_WEBSITES = {
    "bbl": "https://www.bangkokbank.com/en",
    "kbank": "https://www.kasikornbank.com/en/",
    "scb": "https://www.scb.co.th/en/personal-banking.html",
    "ktb": "https://krungthai.com/en/personal",
}


def label(en, th):
    return th if thai() else en


def profile_name(key):
    return HOLDERS[key][0]


def packaged_documents(key):
    if key not in PROFILE_IDS:
        raise ValueError("Unknown demo profile")
    folder = PACKS / key
    return {path.relative_to(folder).as_posix(): path.read_bytes()
            for path in sorted(folder.rglob("*.pdf"))}


def portfolio(key):
    portfolios = st.session_state.setdefault("portfolios", {})
    if key not in portfolios:
        samples = packaged_documents(key)
        portfolios[key] = {"samples": samples, "documents": samples.copy(), "result": None}
    elif "samples" not in portfolios[key]:
        portfolios[key]["samples"] = packaged_documents(key)
        portfolios[key]["result"] = None  # Reassess evidence held by sessions opened before this release.
    return portfolios[key]


def assessment(key):
    state = portfolio(key)
    if state["result"] is None or "wages" not in state["result"]:
        state["result"] = assess_profile(key, state["documents"])
    return state["result"]


def report_sections(result):
    sales = ledger.Section("sales", "Business sales", "ยอดขาย", "Verified customer receipts, grouped by month.")
    bills = ledger.Section("bills", "Business bills", "บิลของร้าน", "Verified bills attributed to this business.")
    wages = ledger.Section("wages", "Verified wages", "ค่าจ้างที่ยืนยันแล้ว", "Payments matched to a verified employer.")
    for row in result["wages"]:
        wages.rows.append(ledger.Row(date.fromisoformat(row["date"][:10]), "Wage payment", "Verified employer",
                                     row["amount"], "Counted"))
    for month, total in sorted(result["monthly_sales"].items()):
        sales.rows.append(ledger.Row(date.fromisoformat(month + "-01"), month, "Customer receipts",
                                     total, "Counted"))
    for bill in result["bills"]:
        if not bill["verified"]:
            continue
        due = date.fromisoformat(bill["due_date"][:10])
        paid = bill.get("paid_date")
        when = date.fromisoformat(paid[:10]) if paid else due
        status = ("On time" if bill["on_time"] else "Late") if paid else "Unpaid"
        bills.rows.append(ledger.Row(when, str(bill["bill_type"]).replace("_", " ").title(),
                                     bill.get("payee") or "", bill["amount_thb"], status,
                                     f"Due {due.isoformat()}"))
    bills.rows.sort(key=lambda row: row.when)
    return [section for section in (sales, wages, bills) if section.rows]


def report_bytes(profile_id, result):
    score = result["score"]
    return build_pdf(profile_name(profile_id), screens.PERSONAS[profile_id]["kind"], report_sections(result),
                     f"{score} / 850" if score is not None else "Not scored",
                     reasons=result["reasons"] or ["Insufficient eligible business history for a score."],
                     review_required=result["review"]["review_required"],
                     assets=result["assets"])


def score_card(result):
    score = result["score"]
    if score is None:
        number = label("More business history needed", "ต้องการประวัติธุรกิจเพิ่มเติม")
        screens.md(f'<section class="vc-hero"><div class="vc-hero-label">{t("Your Soi Score")}</div>'
                   f'<div class="vc-empty-score">{number}</div></section>')
        return
    center = (f'<span class="vc-ring-label">{t("Credit score")}</span><span class="vc-ring-num">{score}</span>'
              f'<span class="vc-ring-of">{t("out of 850")}</span>')
    screens.md(f'<section class="vc-hero"><div class="vc-hero-label">{t("Your Soi Score")}</div>'
               f'<div class="vc-hero-ring">{screens.ring(score, score, "lg", center)}'
               f'<span class="vc-band vc-ring-band">{screens.esc(result["band"] or "")}</span></div>'
               f'<div class="vc-flag" aria-hidden="true"></div></section>')


def home(key, result):
    display = profile_name(key)
    screens.md(f'<div class="vc-top"><div><h1 class="vc-hello">{t("Good morning")}, {screens.esc(display)}</h1>'
               f'<div class="vc-sub">{screens.esc(t(screens.PERSONAS[key]["kind"]))} · <span class="vc-sample">{t("Sample data")}</span></div>'
               '</div><img class="soi-home-logo" src="app/static/branding/soi-score-home.png" '
               'width="112" height="42" alt="Soi Score"></div>')
    score_card(result)
    stats = result["summary"]
    st.button(t("Add evidence"), key="cta-add", on_click=screens.go, args=("Evidence",),
              icon=":material/add:", type="primary", width="stretch")
    evidence_card(t("What’s building your score"), [
        (label("Verified business sales", "ยอดขายธุรกิจที่ยืนยัน"), format_baht(stats["sales_thb"])),
        (t("Verified wages"), format_baht(stats["verified_wages_thb"])),
        (label("Verified business bills", "บิลธุรกิจที่ยืนยัน"), stats["verified_bills_count"]),
    ])
    if result["reasons"]:
        with st.expander(label("Score calculation details", "รายละเอียดการคำนวณคะแนน")):
            for reason in result["reasons"]:
                st.write(reason)
    if result["score"] is None:
        st.info(label("Add business statements with more covered days and qualifying sales.",
                      "เพิ่มรายการเดินบัญชีธุรกิจที่มีประวัติและยอดขายเพียงพอ"))
    if result["review"]["review_required"]:
        st.warning(label("Manual review required", "ต้องตรวจสอบเพิ่มเติม"))


def evidence_card(title, rows):
    items = "".join(f'<li><div class="vc-li-main">{screens.esc(name)}</div>'
                    f'<strong class="vc-num">{screens.esc(value)}</strong></li>' for name, value in rows)
    screens.md(f'<section class="vc-card"><div class="vc-card-head"><h2>{screens.esc(title)}</h2></div>'
               f'<ul class="vc-list">{items}</ul></section>')


def add_uploads(key):
    files = st.session_state.get(f"upload-{key}", [])
    state = portfolio(key)
    # The picker returns its entire current selection, including removals.
    # Restore the pre-picker evidence when a replacement is deselected.
    documents = state["before_uploads"].copy()
    for file in files:
        name = Path(file.name.replace("\\", "/")).name
        documents[name] = file.getvalue()
    if documents != state["documents"]:
        state["documents"] = documents
        state["result"] = None


def remove_saved_upload(key, filename):
    state = portfolio(key)
    for documents in (state["documents"], state["before_uploads"]):
        if filename in state["samples"]:
            documents[filename] = state["samples"][filename]
        else:
            documents.pop(filename, None)
    state["result"] = None


_PAYMENT_TYPES = {
    "business_sale": "Customer payment", "personal_transfer": "Personal transfer",
    "own_transfer": "Own-account transfer", "loan_received": "Loan disbursement",
    "wage_income": "Wages", "wage_income_unverified": "Unconfirmed wages",
    "unresolved": "Unclassified payment",
}


def transaction_examples(result):
    """Show a current receipt and, when available, a personal transfer from the same portfolio."""
    incoming = [row for row in reversed(result["audit"]) if row["direction"] == "in"]
    accepted = {sale["tx_id"] for sale in result["sales"]}
    receipt = next((row for row in incoming if row["tx_id"] in accepted), None)
    eligible = accepted.union(wage["tx_id"] for wage in result["wages"])
    excluded = [row for row in incoming if row["tx_id"] not in eligible]
    transfer = next((row for row in excluded if row["classification"] == "personal_transfer"),
                    next(iter(excluded), None))
    return [(row, counts) for row, counts in ((receipt, True), (transfer, False)) if row is not None]


def transaction_review(key, result):
    stats = result["summary"]
    metrics = [(t("Business receipts"), stats["sales_count"]), (t("Excluded inflows"), stats["excluded_inflows_count"]),
               (t("Verified bills"), stats["verified_bills_count"])]
    fields = "".join(f"<div><dt>{name}</dt><dd>{value:,}</dd></div>" for name, value in metrics)
    screens.md(f'<h1 class="vc-title">{t("Evidence")}</h1><div class="vc-sub">{screens.esc(profile_name(key))}'
               f' · {fdate(date.fromisoformat(result["as_of"]))}</div>')
    screens.md(f'<section class="vc-report-card vc-evidence-summary"><div class="vc-rc-top">'
               f'{t("Business sales in your statements")}</div><strong>{format_baht(stats["sales_thb"])}</strong>'
               f'<div class="vc-rc-top">{t("Verified wages")} · {format_baht(stats["verified_wages_thb"])}</div>'
               f'<dl class="vc-evidence-metrics">{fields}</dl><div class="vc-flag" aria-hidden="true"></div></section>')
    examples = transaction_examples(result)
    sources = {row.get("source_document", "") for row, _ in examples}
    shared_source = sources.pop() if len(sources) == 1 else ""
    cards = []
    for row, counts in examples:
        status = t("Counted as sales") if counts else t("Excluded from sales")
        style = "verified" if counts else "rejected"
        title = t(_PAYMENT_TYPES.get(row["classification"], "Unclassified payment"))
        raw_reason = row["reason"]
        if raw_reason == "Regular payer that looks like wages. Declare the employer to count it":
            raw_reason = "The payment pattern resembles wages."
        reason = t(raw_reason)
        source = screens.esc(row.get("source_document", ""))
        source_line = f'<small>{t("Source")} · {source}</small>' if source and not shared_source else ""
        cards.append(f'<article><span class="vc-chip {style}">{status}</span>'
                     f'<strong>{format_baht(row["amount"])}</strong><b>{title}</b>'
                     f'<time>{fdate(date.fromisoformat(row["date"][:10]))}</time>'
                     f'<p>{screens.esc(reason)}</p>{source_line}</article>')
    if cards:
        footer = (f'<div class="vc-evidence-source">{t("Source")} · {screens.esc(shared_source)}</div>'
                  if shared_source else "")
        screens.md(f'<section class="vc-card"><div class="vc-card-head"><h2>{t("How payments were classified")}</h2>'
                   f'</div><div class="vc-evidence-examples">{"".join(cards)}</div>{footer}</section>')
    else:
        st.info(t("No incoming payments to show. Upload a statement to see how its payments are classified."))
    for reason in result["review"]["review_reasons"]:
        st.warning(reason)
    if result["audit"]:
        with st.expander(t("All transaction decisions")):
            st.dataframe(result["audit"], hide_index=True, width="stretch", column_order=[
                "date", "direction", "amount", "classification", "reason", "source_document", "tx_id",
                "counterparty_ref", "counterparty_role", "vendor_id"],
                column_config={"date": t("Date"), "amount": t("Amount (THB)"), "direction": t("Direction"),
                               "classification": t("Classification"), "reason": t("Reason"),
                               "source_document": t("Source")})


def evidence(key, result):
    transaction_review(key, result)
    state = portfolio(key)
    upload_key = f"upload-{key}"
    if upload_key not in st.session_state or "before_uploads" not in state:
        state["before_uploads"] = state["documents"].copy()
    with st.container(key="panel-evidence-upload"):
        screens.md(f'<div class="vc-card-head"><h2>{t("Add evidence")}</h2></div>')
        files = st.file_uploader(label("Add documents for this account","เพิ่มเอกสารของบัญชีนี้"), type="pdf",
                         accept_multiple_files=True, key=upload_key, on_change=add_uploads, args=(key,),
                         label_visibility="collapsed")
        st.caption(label("Account holder","ชื่อเจ้าของบัญชี") + " · " + profile_name(key))
    selected = {Path(file.name.replace("\\", "/")).name for file in files}
    if not result["documents"]:
        return
    screens.md(f'<div class="vc-section"><h2>{t("Source documents")} · {len(result["documents"])}</h2></div>')
    for doc in sorted(result["documents"], key=lambda d: (d["status"] == "verified", d["eid"] != "receipts", d["filename"])):
        status = t(doc["status"].capitalize())
        with st.expander(f'{doc["filename"]} · {status}'):
            st.write(label("Account name matches","ชื่อตรงกับบัญชี") if doc["holder_match"] else
                     label("Account name could not be verified","ยังยืนยันชื่อบัญชีไม่ได้"))
            if doc.get("reason"):
                st.write(doc["reason"])
            for check in doc.get("checks", []):
                st.caption(f'{"✓" if check["ok"] else "✗"} {check["label"]} · {check["detail"]}')
            filename = doc["filename"]
            source = state["documents"].get(filename)
            if filename not in selected and source != state["samples"].get(filename):
                st.button(label("Remove uploaded version", "นำเอกสารที่อัปโหลดออก"),
                          key=f"remove-{key}-{filename}", on_click=remove_saved_upload, args=(key, filename))
            if source is not None:
                st.download_button(label("View source PDF","ดาวน์โหลดเอกสารต้นฉบับ"), source,
                                   file_name=Path(doc["filename"]).name, mime="application/pdf",
                                   key=f'source-{key}-{doc["filename"]}')


def profile(key, result):
    screens.md(f'<h1 class="vc-title">{t("Profile")}</h1>')
    score = result["score"]
    stats = result["summary"]
    if score is None:
        face = '<div class="vc-report-empty" aria-hidden="true"><span>—</span></div>'
        band = t("Not yet scored")
    else:
        center = f'<span class="vc-ring-num md">{score}</span><span class="vc-ring-of">{t("of 850")}</span>'
        face = screens.ring(score, score, "md", center)
        band = label("Band ", "ระดับ ") + result["band"]
    meta = [(label("Assessed", "ประเมินเมื่อ"), fdate(date.fromisoformat(result["as_of"]))),
            (label("Documents", "เอกสาร"), len(result["documents"])),
            (t("Verified"), sum(d["status"] == "verified" for d in result["documents"]))]
    fields = "".join(f'<div><dt>{name}</dt><dd>{value}</dd></div>' for name, value in meta)
    screens.md(f'<section class="vc-report-card"><div class="vc-rc-top">{t("Soi Score report")}'
               f'<span class="vc-sample on-navy">{t("Sample")}</span></div>'
               f'<div class="vc-rc-main">{face}<div class="vc-rc-who"><b>{screens.esc(profile_name(key))}</b>'
               f'<span>{screens.esc(t(screens.PERSONAS[key]["kind"]))}</span>'
               f'<span class="vc-band">{screens.esc(band)}</span></div></div>'
               f'<dl class="vc-rc-meta">{fields}</dl><div class="vc-flag" aria-hidden="true"></div></section>')
    download_report(key, result)
    evidence_card(t("What your report includes"), [
        (label("Business receipts accepted", "รายการขายที่นับเป็นรายได้ธุรกิจ"), stats["sales_count"]),
        (t("Verified wages"), format_baht(stats["verified_wages_thb"])),
        (label("Verified business bills", "บิลธุรกิจที่ยืนยัน"), stats["verified_bills_count"]),
        (label("Inflows excluded", "รายการเงินเข้าที่ไม่นับ"), stats["excluded_inflows_count"]),
    ])
    st.button(t("Evidence"), icon=":material/description:", on_click=screens.go, args=("Evidence",))
    screens.md(f'<div class="vc-section"><h2>{label("Collateral estimates","มูลค่าหลักประกันโดยประมาณ")}</h2></div>')
    st.caption(label("Lenders assess collateral separately from the business score.",
                     "ผู้ให้กู้ประเมินหลักประกันแยกจากคะแนนธุรกิจ"))
    if not result["assets"]:
        st.caption(label("No ownership document on file.", "ยังไม่มีเอกสารแสดงกรรมสิทธิ์"))
    for asset in result["assets"]:
        with st.container(border=True):
            st.write(str(asset["asset_type"]).replace("_"," ").title())
            st.write(label("Estimated value","มูลค่าประมาณ"), screens.thb(asset["estimated_value_thb"])
                     if asset["estimated_value_thb"] is not None else "—")
            st.write(label("Lendable value","มูลค่าที่ใช้เป็นหลักประกัน"), screens.thb(asset["lendable_value_thb"])
                     if asset["lendable_value_thb"] is not None else "—")
            st.caption(str(asset["collateral_status"]).replace("_"," "))
            if asset.get("valuation_basis"):
                st.caption(asset["valuation_basis"])


def download_report(key, result):
    stats = result["summary"]
    if stats["sales_count"] or result["wages"] or stats["verified_bills_count"] or result["assets"]:
        st.download_button(t("Download PDF statement"), report_bytes(key, result),
                           file_name=f"SoiScore_{key}.pdf", mime="application/pdf", key="dl-statement",
                           type="primary", icon=":material/download:", width="stretch")


def report(key, result):
    st.title(t("Your score report"))
    score = result["score"]
    score_line = f"{score} / 850" if score is not None else t("Not yet scored")
    stats = result["summary"]
    screens.md(f'<section class="vc-report-card vc-statement"><div class="vc-rc-top">'
               f'<span>{t("Soi Score report")}</span><span class="vc-sample on-navy">{t("Sample")}</span>'
               f'</div><div class="vc-st-period">{screens.esc(profile_name(key))}</div>'
               f'<dl class="vc-st-grid"><div><dt>{t("Credit score")}</dt><dd>{score_line}</dd></div>'
               f'<div><dt>{t("Business sales")}</dt><dd>{format_baht(stats["sales_thb"])}</dd></div>'
               f'<div><dt>{t("Verified wages")}</dt><dd>{format_baht(stats["verified_wages_thb"])}</dd></div>'
               f'<div><dt>{label("Verified bills", "บิลที่ยืนยัน")}</dt><dd>{stats["verified_bills_count"]}</dd></div>'
               f'<div><dt>{label("Days in scoring window", "วันที่มีข้อมูลในช่วงคำนวณคะแนน")}</dt><dd>{stats["covered_days"]}</dd></div>'
               f'</dl><div class="vc-flag" aria-hidden="true"></div></section>')
    st.caption(label("Fictional demo records. Sales cover the full statement. The fixed scorecard uses eligible activity in the latest six months.",
                     "ข้อมูลสมมติสำหรับการสาธิต ยอดขายมาจากรายการเดินบัญชีทั้งหมด เกณฑ์คะแนนคงที่ใช้กิจกรรมในช่วงหกเดือนล่าสุด"))
    if score is None:
        st.info(label("Insufficient eligible history for a score. The report shows the verified evidence available.",
                      "ประวัติที่ผ่านเกณฑ์ยังไม่เพียงพอสำหรับคะแนน รายงานแสดงหลักฐานที่ตรวจสอบแล้ว"))
    download_report(key, result)
    for section in report_sections(result):
        with st.expander(section.thai if thai() else section.title):
            st.dataframe([{"Date": row.when, "Item": row.what, "THB": row.amount, "Status": row.status}
                          for row in section.rows], hide_index=True, width="stretch")
    with st.container(key="panel-send"):
        st.subheader(label("Share with a bank","ส่งรายงานให้ธนาคาร"))
        st.write(label("Download the PDF and submit it through your chosen bank’s application channel.",
                       "ดาวน์โหลดรายงานและยื่นผ่านช่องทางสมัครของธนาคารที่คุณเลือก"))
        bank = st.selectbox(t("Bank"), list(BANK_WEBSITES), format_func=screens.bank,
                            index=None, placeholder=t("Choose a bank"), key="bank-choice")
        if bank:
            st.link_button(screens.bank(bank), BANK_WEBSITES[bank], icon=":material/open_in_new:")
        st.caption(label("This demo does not submit an application or transmit your report.",
                         "ระบบสาธิตนี้ไม่ส่งใบสมัครหรือรายงานให้ธนาคาร"))


def reset_pack(key):
    st.session_state["portfolios"].pop(key, None)
    st.session_state.pop(f"upload-{key}", None)


def settings(key, result):
    screens.md(f'<h1 class="vc-title">{t("Settings")}</h1>')
    with st.container(key="panel-lang"):
        screens._panel_head("Language", "ภาษา", "Choose the app language.")
        st.radio("Language", ["en", "th"], key="lang_pick", index=int(thai()),
                 format_func=lambda v: {"en": "English", "th": "ไทย"}[v],
                 on_change=screens._set_lang, horizontal=True, label_visibility="collapsed")
    with st.container(key="panel-data"):
        screens._panel_head("Your data", "ข้อมูลของคุณ")
        st.write(f'**{profile_name(key)}** · {len(result["documents"])} ' + label("documents", "เอกสาร"))
        st.button(label("Review documents", "ตรวจสอบเอกสาร"), on_click=screens.go, args=("Evidence",),
                  width="stretch", icon=":material/description:")
        with st.expander(label("Restore sample documents", "คืนค่าเอกสารตัวอย่าง")):
            st.write(label("Replace this merchant’s uploads with the original demo documents.",
                           "แทนที่เอกสารที่อัปโหลดของร้านนี้ด้วยเอกสารตัวอย่างเดิม"))
            st.button(label("Confirm restore", "ยืนยันการคืนค่า"), key=f"restore-{key}",
                      on_click=reset_pack, args=(key,), width="stretch")
