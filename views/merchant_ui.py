"""Adi's merchant screens backed by the current document assessment."""
from __future__ import annotations

from datetime import date
from pathlib import Path

import streamlit as st

from src.merchant_profile import assess_profile
from views import ledger, screens
from views.i18n import t, thai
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
    if state["result"] is None:
        state["result"] = assess_profile(key, state["documents"])
    return state["result"]


def report_sections(result):
    sales = ledger.Section("sales", "Business sales", "ยอดขาย", "Verified customer receipts, grouped by month.")
    bills = ledger.Section("bills", "Business bills", "บิลของร้าน", "Verified bills attributed to this business.")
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
    return [section for section in (sales, bills) if section.rows]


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
        screens.md(f'<section class="vc-hero"><div class="vc-hero-label">{t("Your VendorCredit score")}</div>'
                   f'<div class="vc-empty-score">{number}</div></section>')
        return
    center = (f'<span class="vc-ring-label">{t("Credit score")}</span><span class="vc-ring-num">{score}</span>'
              f'<span class="vc-ring-of">{t("out of 850")}</span>')
    screens.md(f'<section class="vc-hero"><div class="vc-hero-label">{t("Your VendorCredit score")}</div>'
               f'<div class="vc-hero-ring">{screens.ring(score, score, "lg", center)}'
               f'<span class="vc-band vc-ring-band">{screens.esc(result["band"] or "")}</span></div>'
               f'<div class="vc-flag" aria-hidden="true"></div></section>')


def home(key, result):
    display = profile_name(key)
    screens.md(f'<div class="vc-top"><div><h1 class="vc-hello">{t("Good morning")}, {screens.esc(display)}</h1>'
               f'<div class="vc-sub">{screens.esc(t(screens.PERSONAS[key]["kind"]))} · {t("Sample data")}</div>'
               f'</div><div class="vc-avatar">{screens.esc(display[0])}</div></div>')
    score_card(result)
    stats = result["summary"]
    a, b = st.columns(2)
    a.metric(label("Verified business sales","ยอดขายธุรกิจที่ยืนยัน"), format_baht(stats["sales_thb"]))
    b.metric(label("Verified business bills","บิลธุรกิจที่ยืนยัน"), stats["verified_bills_count"])
    st.subheader(t("What’s building your score"))
    for reason in result["reasons"]:
        st.write(reason)
    if result["score"] is None:
        st.info(label("Add business statements with more covered days and qualifying sales.",
                      "เพิ่มรายการเดินบัญชีธุรกิจที่มีประวัติและยอดขายเพียงพอ"))
    if result["review"]["review_required"]:
        st.warning(label("Manual review required", "ต้องตรวจสอบเพิ่มเติม"))
    st.button(t("Add evidence"), key="cta-add", on_click=screens.go, args=("Evidence",),
              icon=":material/add:", type="primary", width="stretch")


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


def evidence(key, result):
    st.title(t("Evidence"))
    state = portfolio(key)
    upload_key = f"upload-{key}"
    if upload_key not in st.session_state or "before_uploads" not in state:
        state["before_uploads"] = state["documents"].copy()
    files = st.file_uploader(label("Add documents for this account","เพิ่มเอกสารของบัญชีนี้"), type="pdf",
                     accept_multiple_files=True, key=upload_key, on_change=add_uploads, args=(key,))
    selected = {Path(file.name.replace("\\", "/")).name for file in files}
    st.caption(label("Account holder","ชื่อเจ้าของบัญชี") + " · " + profile_name(key))
    if not result["documents"]:
        st.info(label("Upload a statement or a bill to begin.", "อัปโหลดรายการเดินบัญชีหรือบิลเพื่อเริ่มต้น"))
    for doc in result["documents"]:
        with st.expander(f'{doc["filename"]} · {doc["status"]}'):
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
    stats = result["summary"]
    st.subheader(label("Transaction review","การตรวจสอบรายการ"))
    st.write(label("Business receipts accepted","รายการขายที่นับเป็นรายได้ธุรกิจ"), stats["sales_count"])
    st.write(label("Inflows excluded","รายการเงินเข้าที่ไม่นับ"), stats["excluded_inflows_count"])
    for reason in result["review"]["review_reasons"]:
        st.warning(reason)
    if result["audit"]:
        with st.expander(label("View classification decisions","ดูผลการจำแนกรายการ")):
            st.dataframe(result["audit"], hide_index=True, width="stretch")


def profile(key, result):
    st.title(t("Profile"))
    st.subheader(profile_name(key))
    st.write(t(screens.PERSONAS[key]["kind"]))
    st.subheader(label("Collateral estimates","มูลค่าหลักประกันโดยประมาณ"))
    st.caption(label("Lenders assess collateral separately from the business score.",
                     "ผู้ให้กู้ประเมินหลักประกันแยกจากคะแนนธุรกิจ"))
    if not result["assets"]:
        st.info(label("No asset evidence in this profile.", "ยังไม่มีหลักฐานทรัพย์สิน"))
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


def report(key, result):
    st.title(t("Your score report"))
    score = result["score"]
    score_line = f"{score} / 850" if score is not None else t("Not yet scored")
    stats = result["summary"]
    screens.md(f'<section class="vc-report-card vc-statement"><div class="vc-rc-top">'
               f'<span>{t("VendorCredit score report")}</span><span class="vc-sample on-navy">{t("Sample")}</span>'
               f'</div><div class="vc-st-period">{screens.esc(profile_name(key))}</div>'
               f'<dl class="vc-st-grid"><div><dt>{t("Credit score")}</dt><dd>{score_line}</dd></div>'
               f'<div><dt>{t("Business sales")}</dt><dd>{format_baht(stats["sales_thb"])}</dd></div>'
               f'<div><dt>{label("Verified bills", "บิลที่ยืนยัน")}</dt><dd>{stats["verified_bills_count"]}</dd></div>'
               f'<div><dt>{label("Days in scoring window", "วันที่มีข้อมูลในช่วงคำนวณคะแนน")}</dt><dd>{stats["covered_days"]}</dd></div>'
               f'</dl><div class="vc-flag" aria-hidden="true"></div></section>')
    st.caption(label("Fictional demo records. Sales cover the full statement. The fixed scorecard uses eligible activity in the latest six months.",
                     "ข้อมูลสมมติสำหรับการสาธิต ยอดขายมาจากรายการเดินบัญชีทั้งหมด เกณฑ์คะแนนคงที่ใช้กิจกรรมในช่วงหกเดือนล่าสุด"))
    if score is None:
        st.info(label("Insufficient eligible history for a score. The report shows the verified evidence available.",
                      "ประวัติที่ผ่านเกณฑ์ยังไม่เพียงพอสำหรับคะแนน รายงานแสดงหลักฐานที่ตรวจสอบแล้ว"))
    if (stats["sales_count"] or stats["verified_bills_count"] or result["assets"]):
        st.download_button(t("Download PDF statement"), report_bytes(key, result),
                           file_name=f"VendorCredit_{key}.pdf", mime="application/pdf", key="dl-statement",
                           type="primary", icon=":material/download:", width="stretch")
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
    st.title(t("Settings"))
    st.segmented_control(t("Language"), ["en", "th"], key="lang_pick", default=st.session_state.lang,
                         format_func=lambda v: {"en": "English", "th": "ไทย"}[v],
                         on_change=screens._set_lang)
    st.subheader(t("Your data"))
    st.write(label("Restore this sample profile’s original documents.","คืนเอกสารตัวอย่างเดิมของโปรไฟล์นี้"))
    st.button(label("Restore sample documents","คืนค่าเอกสารตัวอย่าง"), on_click=reset_pack, args=(key,))
