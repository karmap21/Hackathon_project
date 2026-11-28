"""Proof checks for uploaded documents and linked bank apps.

Every point on the score needs proof. An uploaded PDF is read (text layer, not
OCR) and checked for: what kind of document it is, the account holder's name,
who issued it, and how many dated months it covers. These are automated checks
for the demo, not bank-grade verification (no signatures or issuer APIs).

Spec for demo files (Diya): see HANDOVER_UI.md › "PDFs that pass the checks".
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from datetime import date, datetime

from pypdf import PdfReader

MIN_MONTHS = 3

# Full account-holder names per demo person (English and Thai forms accepted)
HOLDERS = {
    "somchai": ("Somchai Jaidee", "สมชาย ใจดี"),
    "nok": ("Nok Srisuk", "นก ศรีสุข"),
    "new": (),  # new user: accept any name, they set it from their first document
}

# evidence id → (keywords that identify the document, accepted issuers)
DOC_TYPES = [
    ("mortgage", r"mortgage|home loan|housing loan|สินเชื่อบ้าน|ผ่อนบ้าน", r"bank|ธนาคาร"),
    ("rent", r"\brent\b|rental|ค่าเช่า|lease", r"landlord|ผู้ให้เช่า|lessor|receipt|ใบเสร็จ"),
    ("elec", r"electricity|ค่าไฟฟ้า|การไฟฟ้า", r"\bMEA\b|\bPEA\b|Metropolitan Electricity|Provincial Electricity|การไฟฟ้านครหลวง|การไฟฟ้าส่วนภูมิภาค"),
    ("water", r"\bwater\b|ค่าน้ำ|ประปา", r"\bMWA\b|\bPWA\b|Metropolitan Waterworks|Provincial Waterworks|การประปานครหลวง|การประปาส่วนภูมิภาค"),
    ("phone", r"mobile|postpaid|phone bill|ค่าโทรศัพท์|ค่าบริการโทรศัพท์", r"\bAIS\b|\bTrue\b|\bdtac\b|NT\b|mobile operator|ผู้ให้บริการ"),
    ("land", r"title deed|chanote|โฉนด", r"land department|กรมที่ดิน|land office"),
    ("motorbike", r"vehicle registration|motorcycle|motorbike|ทะเบียนรถ", r"department of land transport|กรมการขนส่ง|DLT"),
    ("gold", r"\bgold\b|ทองคำ|ทองรูปพรรณ", r"gold shop|ร้านทอง|goldsmith|YLG|Hua Seng Heng|ห้างทอง"),
    # bank statements last: most other documents mention a bank somewhere
    ("receipts", r"statement|รายการเดินบัญชี|account activity|e-statement",
     r"Bangkok Bank|Kasikorn|KBank|\bSCB\b|Siam Commercial|Krungthai|\bKTB\b|ธนาคาร"),
]

_MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_TH_MONTHS = {m: i for i, m in enumerate(["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."], 1)}


@dataclass
class Check:
    ok: bool
    label: str        # English; translated at render time
    detail: str = ""


@dataclass
class Proof:
    eid: str | None           # evidence id it proves, None if unrecognised
    status: str               # "verified" | "failed" | "checking"
    file: str
    source: str               # "upload" | "bank:<key>" | "on file"
    checked: datetime = field(default_factory=datetime.now)
    checks: list[Check] = field(default_factory=list)
    months: int = 0
    transfers: int = 0        # personal transfers spotted on a statement (excluded)


def _year(y: int) -> int:
    return y - 543 if y > 2400 else y  # Thai Buddhist-era years


def months_found(text: str) -> set[tuple[int, int]]:
    found = set()
    for d, m, y in re.findall(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b", text):
        if 1 <= int(m) <= 12:
            found.add((_year(int(y)), int(m)))
    for y, m, d in re.findall(r"\b(\d{4})-(\d{2})-(\d{2})\b", text):
        if 1 <= int(m) <= 12:
            found.add((_year(int(y)), int(m)))
    for mon, y in re.findall(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{4})\b", text, re.I):
        found.add((_year(int(y)), _MONTHS[mon[:3].lower()]))
    for mon, y in re.findall(r"(ม\.ค\.|ก\.พ\.|มี\.ค\.|เม\.ย\.|พ\.ค\.|มิ\.ย\.|ก\.ค\.|ส\.ค\.|ก\.ย\.|ต\.ค\.|พ\.ย\.|ธ\.ค\.)\s*(\d{4})", text):
        found.add((_year(int(y)), _TH_MONTHS[mon]))
    return {(y, m) for y, m in found if 2000 <= y <= date.today().year + 1}


def read_text(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages[:20])


def check_pdf(data: bytes, filename: str, persona: str) -> Proof:
    checks: list[Check] = []
    try:
        text = read_text(data)
    except Exception:
        return Proof(None, "failed", filename, "upload",
                     checks=[Check(False, "Readable PDF", "This file couldn’t be opened as a PDF.")])
    if len(text.strip()) < 40:
        return Proof(None, "failed", filename, "upload",
                     checks=[Check(False, "Readable PDF", "No text found. Upload the PDF from your bank or biller, not a scan or photo.")])
    checks.append(Check(True, "Readable PDF"))

    eid = issuer_ok = None
    for key, kind_re, issuer_re in DOC_TYPES:
        if re.search(kind_re, text, re.I):
            eid = key
            issuer = re.search(issuer_re, text, re.I)
            issuer_ok = issuer.group(0) if issuer else None
            break
    if not eid:
        checks.append(Check(False, "Document type", "Not a bill, statement, receipt or ownership document we recognise."))
        return Proof(None, "failed", filename, "upload", checks=checks)
    checks.append(Check(True, "Document type", eid))
    checks.append(Check(bool(issuer_ok), "Issuer", issuer_ok or "No recognised biller, bank or authority on the document."))

    names = HOLDERS.get(persona, ())
    if names:
        name_hit = next((n for n in names if n.lower() in text.lower()), None)
        checks.append(Check(bool(name_hit), "Name matches account holder",
                            name_hit or f"Expected {names[0]}; the name on the document doesn’t match."))
    else:
        checks.append(Check(True, "Name matches account holder", "New account: name taken from this document"))

    months = months_found(text)
    is_ownership = eid in ("land", "motorbike", "gold")
    if is_ownership:
        checks.append(Check(bool(months), "Dated", "Has an issue date" if months else "No date found on the document."))
    else:
        checks.append(Check(len(months) >= MIN_MONTHS, f"At least {MIN_MONTHS} months",
                            f"{len(months)} month(s) of payments found"))

    transfers = len(re.findall(r"personal transfer|transfer from|โอนเงินจาก|รับโอนจาก", text, re.I)) if eid == "receipts" else 0
    ok = all(c.ok for c in checks)
    status = ("checking" if eid == "land" else "verified") if ok else "failed"
    return Proof(eid, status, filename, "upload", checks=checks, months=len(months), transfers=transfers)


def bank_import(bank_key: str, bank_name: str, persona: str) -> Proof:
    """Simulated read-only open-banking import: 6 months of statements, same checks applied."""
    holder = (HOLDERS.get(persona) or ("New account holder",))[0]
    checks = [Check(True, "Readable PDF", "Imported directly from the bank app"),
              Check(True, "Document type", "receipts"),
              Check(True, "Issuer", bank_name),
              Check(True, "Name matches account holder", holder),
              Check(True, f"At least {MIN_MONTHS} months", "6 month(s) of payments found")]
    return Proof("receipts", "verified", f"{bank_name} statement (May–Oct 2026)", f"bank:{bank_key}",
                 checks=checks, months=6, transfers=1)


ON_FILE = {  # proof for each persona's starting evidence (uploaded before the demo)
    "elec": "MEA_bill_Nov2025-Oct2026.pdf", "phone": "Postpaid_bill_May2025-Oct2026.pdf",
    "receipts": "KBank_statement_May-Oct2026.pdf", "water_other": "MWA_bill_Oct2026.pdf",
}


def on_file(eid: str, status: str) -> Proof:
    ok = status != "rejected"
    checks = [Check(True, "Readable PDF"), Check(True, "Document type", eid), Check(True, "Issuer"),
              Check(ok, "Name matches account holder", "" if ok else "The name on the bill is the landlord’s.")]
    return Proof(eid, "verified" if ok else "failed", ON_FILE.get(eid, f"{eid}.pdf"), "on file",
                 checks=checks, months=6)
