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
    # Diya's live-demo upload packs (data/live-demo/demo0N)
    "demo01": ("Mali S.",), "demo02": ("Niran K.",), "demo03": ("Pim T.",),
}

# evidence id → (keywords that identify the document, accepted issuers)
STATEMENT_TITLE = r"account statement|bank statement|e-statement|รายการเดินบัญชี"

DOC_TYPES = [
    ("mortgage", r"mortgage|home loan|housing loan|สินเชื่อบ้าน|ผ่อนบ้าน", r"bank|ธนาคาร"),
    ("rent", r"\brent\b|rental|ค่าเช่า|lease", r"landlord|ผู้ให้เช่า|lessor|receipt|ใบเสร็จ|property"),
    ("elec", r"electricity|ค่าไฟฟ้า|การไฟฟ้า", r"\bMEA\b|\bPEA\b|Metropolitan Electricity|Provincial Electricity|การไฟฟ้านครหลวง|การไฟฟ้าส่วนภูมิภาค"),
    ("water", r"\bwater\b|ค่าน้ำ|ประปา", r"\bMWA\b|\bPWA\b|Metropolitan Waterworks|Provincial Waterworks|การประปา"),
    ("phone", r"mobile|postpaid|phone bill|ค่าโทรศัพท์|ค่าบริการโทรศัพท์", r"\bAIS\b|\bTrue\b|\bdtac\b|NT\b|mobile operator|mobile service|ผู้ให้บริการ"),
    ("land", r"title deed|chanote|โฉนด", r"land department|กรมที่ดิน|land office"),
    ("motorbike", r"vehicle registration|motorcycle|motorbike|ทะเบียนรถ", r"department of land transport|กรมการขนส่ง|DLT"),
    ("gold", r"\bgold\b|ทองคำ|ทองรูปพรรณ", r"gold shop|ร้านทอง|goldsmith|YLG|Hua Seng Heng|ห้างทอง"),
    # bank statements last: most other documents mention a bank somewhere
    ("receipts", r"statement|รายการเดินบัญชี|account activity|e-statement",
     r"Bangkok Bank|Kasikorn|KBank|\bSCB\b|Siam Commercial|Krungthai|\bKTB\b|ธนาคาร|PERSONAL-\d+|account no|เลขที่บัญชี"),
]

_MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_TH_MONTHS = {m: i for i, m in enumerate(["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."], 1)}


BILL_TYPES = {"elec": "electricity", "water": "water", "phone": "phone", "rent": "stall_rent", "mortgage": "mortgage"}

_DUE = r"due(?:\s*date)?|payment\s*due|ครบกำหนด|กำหนดชำระ"
_PAID = r"paid(?:\s*on)?|payment\s*date|date\s*paid|ชำระเมื่อ|วันที่ชำระ|จ่ายเมื่อ"
_UNPAID = r"unpaid|not\s*paid|overdue|ค้างชำระ|ยังไม่ชำระ"


@dataclass
class Payment:
    period: str               # YYYY-MM of the due date
    due: date
    paid: date | None         # None = unpaid
    amount: float | None
    on_time: bool
    days_late: int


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
    payments: list = field(default_factory=list)   # list[Payment] for bills
    issuer: str = ""

    @property
    def on_time_share(self) -> float | None:
        return (sum(p.on_time for p in self.payments) / len(self.payments)) if self.payments else None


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


_MON_RE = r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?"
_TH_MON_RE = r"(ม\.ค\.|ก\.พ\.|มี\.ค\.|เม\.ย\.|พ\.ค\.|มิ\.ย\.|ก\.ค\.|ส\.ค\.|ก\.ย\.|ต\.ค\.|พ\.ย\.|ธ\.ค\.)"


def dates_in(s: str) -> list[tuple[int, date]]:
    """Every full date in a string with its position: 15/05/2026, 2026-05-15, 15 May 2026, 15 พ.ค. 2569."""
    out = []
    pats = [
        (r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b", lambda m: (int(m[3]), int(m[2]), int(m[1]))),
        (r"\b(\d{4})-(\d{2})-(\d{2})\b", lambda m: (int(m[1]), int(m[2]), int(m[3]))),
        (r"\b(\d{1,2})\s+" + _MON_RE + r"\s+(\d{4})\b", lambda m: (int(m[3]), _MONTHS[m[2][:3].lower()], int(m[1]))),
        (r"(\d{1,2})\s*" + _TH_MON_RE + r"\s*(\d{4})", lambda m: (int(m[3]), _TH_MONTHS[m[2]], int(m[1]))),
    ]
    for pat, conv in pats:
        for m in re.finditer(pat, s, re.I):
            y, mo, d = conv(m)
            try:
                out.append((m.start(), date(_year(y), mo, d)))
            except ValueError:
                pass
    return sorted(out)


def _amount(line: str) -> float | None:
    m = re.search(r"(?:THB|฿|baht|บาท)\s*([\d,]+(?:\.\d{2})?)|([\d,]+\.\d{2})\s*(?:THB|บาท)?", line, re.I)
    if not m:
        return None
    return float((m.group(1) or m.group(2)).replace(",", ""))


def payments_in(text: str, as_of: date | None = None) -> list[Payment]:
    """One payment per line that names a due date; the paid date is the date after a 'paid' keyword."""
    as_of = as_of or date.today()
    seen, out = set(), []
    for line in text.splitlines():
        due_kw = re.search(_DUE, line, re.I)
        if not due_kw:
            continue
        ds = dates_in(line)
        due = next((d for pos, d in ds if pos >= due_kw.start()), None) or (ds[0][1] if ds else None)
        if due is None:
            continue
        paid_kw = re.search(_PAID, line, re.I)
        paid = None
        if paid_kw:
            paid = next((d for pos, d in ds if pos >= paid_kw.end() and d != due), None)
            if paid is None:  # 'paid' written before its date in a column layout
                paid = next((d for pos, d in ds if d != due), None)
        if paid is None and not re.search(_UNPAID, line, re.I) and not paid_kw:
            continue
        key = (due, paid)
        if key in seen:
            continue
        seen.add(key)
        late = (paid - due).days if paid else max(0, (as_of - due).days)
        out.append(Payment(f"{due:%Y-%m}", due, paid, _amount(line), paid is not None and paid <= due, max(0, late)))
    if not out:  # one bill per document, dates on separate lines: "Payment due 12 Nov 2026" / "Payment posted 10 Nov 2026"
        due_m = re.search(r"(?:payment\s*due|due\s*date|ครบกำหนด|กำหนดชำระ)[^\n]*", text, re.I)
        due_d = dates_in(due_m.group(0)) if due_m else []
        if due_d:
            due = due_d[0][1]
            paid_m = re.search(r"(?:payment\s*posted|date\s*paid|paid\s*on|ชำระเมื่อ|วันที่ชำระ)[^\n]*", text, re.I)
            paid_d = dates_in(paid_m.group(0)) if paid_m else []
            paid = paid_d[0][1] if paid_d else None
            if paid is None and not re.search(_UNPAID + r"|no payment received", text, re.I):
                return out
            amt = re.search(r"original\s*charge\s*(?:THB|฿)?\s*([\d,]+(?:\.\d{2})?)", text, re.I)
            late = (paid - due).days if paid else max(0, (as_of - due).days)
            out.append(Payment(f"{due:%Y-%m}", due, paid, float(amt.group(1).replace(",", "")) if amt else _amount(due_m.group(0)),
                               paid is not None and paid <= due, max(0, late)))
    return sorted(out, key=lambda p: p.due)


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
    types = DOC_TYPES
    if re.search(STATEMENT_TITLE, text[:400], re.I):  # titled as a statement: don't misread rent payments inside it
        types = [d for d in DOC_TYPES if d[0] == "receipts"] + [d for d in DOC_TYPES if d[0] != "receipts"]
    for key, kind_re, issuer_re in types:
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

    payments = payments_in(text) if eid in BILL_TYPES else []
    months = months_found(text)
    is_ownership = eid in ("land", "motorbike", "gold")
    if is_ownership:
        checks.append(Check(bool(months), "Dated", "Has an issue date" if months else "No date found on the document."))
    elif eid in BILL_TYPES:
        pass  # bills are judged on their due and paid dates below (one month is enough proof per bill)
    else:
        checks.append(Check(len(months) >= MIN_MONTHS, f"At least {MIN_MONTHS} months",
                            f"{len(months)} month(s) of payments found"))

    if eid in BILL_TYPES:
        on_time = sum(p.on_time for p in payments)
        late = [p for p in payments if not p.on_time]
        detail = (f"{len(payments)} payments: {on_time} on time"
                  + (f", {len(late)} late (up to {max(p.days_late for p in late)} days)" if late else "")
                  if payments else "No due and paid dates found on the payment lines.")
        checks.append(Check(len(payments) >= 1, "Due and paid dates", detail))

    transfers = len(re.findall(r"personal transfer|transfer from|family gift|family transfer|move between own accounts|"
                               r"loan disbursement|โอนเงินจาก|รับโอนจาก", text, re.I)) if eid == "receipts" else 0
    ok = all(c.ok for c in checks)
    status = ("checking" if eid == "land" else "verified") if ok else "failed"
    return Proof(eid, status, filename, "upload", checks=checks, months=len(months), transfers=transfers,
                 payments=payments, issuer=issuer_ok or "")


def bill_rows(proofs: list, vendor_id: str) -> list[dict]:
    """Bill payments in MASTER.md's 'Business bills' shape, plus `verified`, for Yash's bill-regularity scoring."""
    rows = []
    for pr in proofs:
        if pr.eid not in BILL_TYPES:
            continue
        name_ok = next((c.ok for c in pr.checks if c.label == "Name matches account holder"), False)
        for i, p in enumerate(pr.payments, 1):
            rows.append(dict(
                vendor_id=vendor_id, bill_id=f"{pr.eid}-{p.period}-{i}", bill_type=BILL_TYPES[pr.eid],
                period=p.period, due_date=p.due.isoformat(), paid_date=p.paid.isoformat() if p.paid else None,
                amount_thb=p.amount, payee=pr.issuer, account_matches_shop=name_ok, evidence_ref=pr.file,
                verified=pr.status == "verified", on_time=p.on_time, days_late=p.days_late))
    return rows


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
    pays = []
    if eid in BILL_TYPES:
        n = {"elec": 12, "phone": 18, "water": 12, "rent": 24, "mortgage": 36}.get(eid, 6)
        y, m = 2026, 10
        for i in range(n):
            due = date(y, m, 15)
            late = eid == "rent" and i == 14
            paid = date(y, m, 19 if late else 10)
            pays.append(Payment(f"{due:%Y-%m}", due, paid, None, not late, 4 if late else 0))
            m -= 1
            if m == 0:
                y, m = y - 1, 12
        pays.reverse()
        checks.append(Check(True, "Due and paid dates",
                            f"{n} payments: {sum(p.on_time for p in pays)} on time" + (", 1 late (up to 4 days)" if eid == "rent" else "")))
    issuer = {"elec": "MEA", "water": "MWA", "phone": "Mobile operator", "water_other": "MWA"}.get(eid, "")
    return Proof(eid, "verified" if ok else "failed", ON_FILE.get(eid, f"{eid}.pdf"), "on file",
                 checks=checks, months=6, payments=pays, issuer=issuer)
