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
    ("rent", r"\brent\b|rental|ค่าเช่า|lease", r"landlord|ผู้ให้เช่า|lessor|[\w ]*property|receipt|ใบเสร็จ"),
    ("elec", r"electricity|ค่าไฟฟ้า|การไฟฟ้า", r"\bMEA\b|\bPEA\b|Metropolitan Electricity|Provincial Electricity|การไฟฟ้านครหลวง|การไฟฟ้าส่วนภูมิภาค"),
    ("water", r"\bwater\b|ค่าน้ำ|ประปา", r"\bMWA\b|\bPWA\b|Metropolitan Waterworks|Provincial Waterworks|การประปา"),
    ("phone", r"mobile|postpaid|phone bill|ค่าโทรศัพท์|ค่าบริการโทรศัพท์", r"\bAIS\b|\bTrue\b|\bdtac\b|(?-i:\bNT\b)|mobile operator|[\w ]*mobile service|ผู้ให้บริการ"),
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
    # Match labelled money before bare decimal columns. Date components like
    # 15.05 in 15.05.2026 must never become the bill amount.
    currency = r"(?:THB|฿|baht|บาท)"
    number = r"[+\-−]?(?:\d{1,3}(?:,\d{3})+|\d+)"
    for pattern in (
        currency + r"\s*(" + number + r"(?:\.\d{2})?)(?![\d.,/])",
        r"(?<![\w.,/+\-−])(" + number + r"(?:\.\d{2})?)\s*" + currency,
        r"(?<![\w.,/+\-−])(" + number + r"\.\d{2})(?![\w.,/\-])",
    ):
        match = re.search(pattern, line, re.I)
        if match:
            return float(match[1].replace(",", "").replace("−", "-"))
    return None


def payments_in(text: str, as_of: date | None = None) -> list[Payment]:
    """One payment per line that names a due date; the paid date is the date after a 'paid' keyword."""
    as_of = as_of or date.today()
    seen, out = set(), []
    for line in text.splitlines():
        due_kw = re.search(_DUE, line, re.I)
        if not due_kw:
            continue
        ds = dates_in(line)
        if not ds:
            continue
        due_pos, due = next((entry for entry in ds if entry[0] >= due_kw.end()), ds[0])
        # Mask negative labels such as "not paid" while preserving date offsets.
        labels = re.sub(_UNPAID, lambda m: " " * len(m.group()), line, flags=re.I)
        paid_kw = re.search(_PAID, labels, re.I)
        paid = None
        if paid_kw:
            # Two entries can carry the same date. Never reuse the due-date entry.
            candidates = [(pos, d) for pos, d in ds if pos != due_pos]
            paid = next((d for pos, d in candidates if pos >= paid_kw.end()), None)
            if paid is None and candidates:
                paid = candidates[0][1]  # column layouts may place the label after the date
        if paid is None and not re.search(_UNPAID, line, re.I) and not paid_kw:
            continue
        amount = _amount(line)
        key = (due, paid, amount)
        if key in seen:
            continue
        seen.add(key)
        late = (paid - due).days if paid else max(0, (as_of - due).days)
        out.append(Payment(f"{due:%Y-%m}", due, paid, amount, paid is not None and paid <= due, max(0, late)))
    if not out:  # one bill per document, dates on separate lines: "Payment due 12 Nov 2026" / "Payment posted 10 Nov 2026"
        # PDF form fields may put the date on the next line beneath its label.
        date_field = r"[^\n]*(?:\n[ \t]*(?=\d)[^\n]*)?"
        due_m = re.search(r"(?:payment\s*due|due\s*date|ครบกำหนด|กำหนดชำระ)" + date_field, text, re.I)
        due_d = dates_in(due_m.group(0)) if due_m else []
        if due_d:
            due = due_d[0][1]
            paid_m = re.search(r"(?:payment\s*posted|date\s*paid|paid\s*on|ชำระเมื่อ|วันที่ชำระ)" + date_field, text, re.I)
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
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def holder_matches(text, names):
    """Prefer the issuer's named account field. A mention in the ledger is insufficient."""
    lines = [" ".join(line.split()) for line in text.splitlines() if line.strip()]
    labelled = re.compile(r"^(?:issued to|billed to|bill to|customer name|account holder(?: name)?|account name|registered owner|owner|ชื่อบัญชี)"
                          r"(?=[\s:\-]|$)\s*[:\-]?\s*(.*)$", re.I)
    fields = []
    for i, line in enumerate(lines):
        field = labelled.fullmatch(line)
        if field:
            fields.append(field[1] or (lines[i + 1] if i + 1 < len(lines) else ""))
        elif re.fullmatch(r"DEMO\d+\s*/\s*PERSONAL-\d+", line, re.I) and i + 1 < len(lines):
            fields.append(lines[i + 1])
    expected = {name.casefold() for name in names}
    if fields:
        return all(field.strip().casefold() in expected for field in fields)
    # Simple exported bills may put the holder alone in the document header.
    return any(line.casefold() in expected for line in lines[:10])


def check_pdf(data: bytes, filename: str, persona: str) -> Proof:
    try:
        text = read_text(data)
    except Exception:
        text = None
    return check_text(text, filename, persona)


def check_text(text: str | None, filename: str, persona: str, *, as_of: date | None = None) -> Proof:
    checks: list[Check] = []
    if text is None:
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
        name_hit = names[0] if holder_matches(text, names) else None
        checks.append(Check(bool(name_hit), "Name matches account holder",
                            name_hit or f"Expected {names[0]}; the name on the document doesn’t match."))
    else:
        checks.append(Check(True, "Name matches account holder", "New account: name taken from this document"))

    payments = payments_in(text, as_of) if eid in BILL_TYPES else []
    months = months_found(text)
    is_ownership = eid in ("land", "motorbike", "gold")
    if is_ownership:
        checks.append(Check(bool(months), "Dated", "Has an issue date" if months else "No date found on the document."))
    elif eid in BILL_TYPES:
        pass  # bills are judged on their due and paid dates below (one month is enough proof per bill)
    else:
        # Several individual monthly statements can supply the model's history together.
        checks.append(Check(bool(months), "Dated statement", f"{len(months)} month(s) found"))

    if eid in BILL_TYPES:
        on_time = sum(p.on_time for p in payments)
        late = [p for p in payments if not p.on_time and p.paid]
        unpaid = [p for p in payments if p.paid is None]
        parts = [f"{len(payments)} payment(s): {on_time} on time"]
        if late:
            parts.append(f"{len(late)} paid late (up to {max(p.days_late for p in late)} days)")
        if unpaid:
            parts.append(f"{len(unpaid)} unpaid ({max(p.days_late for p in unpaid)} days overdue)")
        detail = ", ".join(parts) if payments else "No due and paid dates found on the payment lines."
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


# ── PromptPay / account history: money in from customers, money out to businesses ─────
_PERSONAL = r"family|gift|own account|between own|household|grocery|personal|loan|ครอบครัว|ของขวัญ|ส่วนตัว|เงินกู้"
_WAGES = r"salary|wage|payroll|contract shift|เงินเดือน|ค่าจ้าง"
_BILLPAY = r"bill payment|ค่าไฟ|ค่าน้ำ|ค่าโทร|ค่าเช่า"
_CUSTOMER = r"promptpay|qr|sale|customer|received from|รับเงิน|พร้อมเพย์|ขาย"
_BUSINESS = r"stock|suppl|wholesale|market|\bshop\b|store|co\.|ltd|makro|vendor|ร้าน|บริษัท|ค้าส่ง|วัตถุดิบ"
_MONEY = r"(?<![\d/])-?[\d,]+\.\d{2}\b"


@dataclass
class Txn:
    when: date
    desc: str
    amount: float
    direction: str      # "in" | "out"
    kind: str           # "customer" | "business" | "personal" | "wages" | "bill" | "other"


def transactions_in(text: str) -> list[Txn]:
    """Lines that start with a date and carry an amount (+ optional running balance).
    Direction comes from explicit markers, else from the running balance going up or down."""
    out, prev_bal = [], None
    for m in re.finditer(r"(?:opening balance|ยอดยกมา)\s*\n?\s*([\d,]+\.\d{2})", text, re.I):
        prev_bal = float(m.group(1).replace(",", ""))
        break
    for line in text.splitlines():
        ds = dates_in(line)
        if not ds or ds[0][0] > 2:
            if re.search(r"opening balance|ยอดยกมา", line, re.I):
                prev_bal = None  # a new statement month restarts the balance chain
            continue
        nums = [float(n.replace(",", "")) for n in re.findall(_MONEY, line)]
        if not nums:
            continue
        desc = re.sub(_MONEY, "", line[len(line) - len(line.lstrip()):])
        desc = re.sub(r"^\s*\S+\s+", "", desc).strip(" -|")
        amount, bal = abs(nums[0]), (nums[-1] if len(nums) >= 2 else None)
        direction = None
        if re.search(r"\+\s*[\d,]+\.\d{2}|received|money in|เงินเข้า|รับ", line, re.I) and not re.search(r"paid to", line, re.I):
            direction = "in"
        if re.search(r"(?<![\w])-\s*[\d,]+\.\d{2}|paid to|money out|เงินออก|จ่าย|โอนให้", line, re.I):
            direction = "out"
        if bal is not None and prev_bal is not None:
            if abs(prev_bal + amount - bal) < 0.01:
                direction = "in"
            elif abs(prev_bal - amount - bal) < 0.01:
                direction = "out"
        if bal is not None:
            prev_bal = bal
        if direction is None:
            continue
        low = desc.lower()
        kind = ("personal" if re.search(_PERSONAL, low, re.I) else "wages" if re.search(_WAGES, low, re.I)
                else "bill" if re.search(_BILLPAY, low, re.I)
                else "customer" if direction == "in" and re.search(_CUSTOMER, low, re.I)
                else "business" if direction == "out" and re.search(_BUSINESS, low, re.I) else "other")
        out.append(Txn(ds[0][1], desc, amount, direction, kind))
    return out


@dataclass
class FlowSummary:
    direction: str
    counted: list
    personal: int
    wages: int
    other: int
    months: int

    @property
    def total(self) -> float:
        return sum(t.amount for t in self.counted)


def check_promptpay(data: bytes, filename: str, persona: str, direction: str) -> tuple[Proof, FlowSummary | None]:
    """direction 'in' = money from customers (sales); 'out' = money paid to businesses (suppliers)."""
    eid = "receipts" if direction == "in" else "suppliers"
    try:
        text = read_text(data)
    except Exception:
        return Proof(None, "failed", filename, "upload", checks=[Check(False, "Readable PDF", "This file couldn’t be opened as a PDF.")]), None
    if len(text.strip()) < 40:
        return Proof(None, "failed", filename, "upload", checks=[Check(False, "Readable PDF",
                     "No text found. Upload the PDF from your bank or biller, not a scan or photo.")]), None
    checks = [Check(True, "Readable PDF")]
    txns = transactions_in(text)
    checks.append(Check(bool(txns), "Transaction history", f"{len(txns)} transactions read" if txns else
                        "No dated payments with amounts found. Export your transaction history as a PDF."))
    names = HOLDERS.get(persona, ())
    if names:
        hit = next((n for n in names if n.lower() in text.lower()), None)
        checks.append(Check(bool(hit), "Name matches account holder", hit or f"Expected {names[0]}; the name on the document doesn’t match."))
    mine = [t for t in txns if t.direction == direction]
    want = "customer" if direction == "in" else "business"
    counted = [t for t in mine if t.kind == want]
    months = len({(t.when.year, t.when.month) for t in counted})
    summ = FlowSummary(direction, counted, sum(t.kind == "personal" for t in mine), sum(t.kind == "wages" for t in mine),
                       sum(t.kind in ("other", "bill") for t in mine), months)
    label = "Payments from customers" if direction == "in" else "Payments to businesses"
    checks.append(Check(len(counted) >= 3, label, f"{len(counted)} payments · THB {summ.total:,.0f}" if counted else "None found in this file."))
    checks.append(Check(months >= MIN_MONTHS, f"At least {MIN_MONTHS} months", f"{months} month(s) of payments found"))
    ok = all(c.ok for c in checks)
    return Proof(eid if ok else None, "verified" if ok else "failed", filename, "upload", checks=checks, months=months,
                 transfers=summ.personal if direction == "in" else 0, issuer="PromptPay / account history"), summ


# ── Employer letter (demo check for Rishabh's wage rule) ─────────────────────────
EMPLOYER_WORDS = r"employment|employer|salary|wage|หนังสือรับรอง|ค่าจ้าง|เงินเดือน"


def check_employer_letter(data: bytes, filename: str, persona: str) -> Proof:
    """Demo check: readable PDF + account holder's name + an employment word. Not real verification."""
    try:
        text = read_text(data)
    except Exception:
        return Proof(None, "failed", filename, "upload", checks=[Check(False, "Readable PDF", "This file couldn’t be opened as a PDF.")])
    checks = [Check(len(text.strip()) >= 20, "Readable PDF", "" if len(text.strip()) >= 20 else
                    "No text found. Upload the PDF from your bank or biller, not a scan or photo.")]
    names = HOLDERS.get(persona, ())
    hit = next((n for n in names if n.lower() in text.lower()), None) if names else "New account"
    checks.append(Check(bool(hit), "Name matches account holder", hit or f"Expected {names[0]}; the name on the document doesn’t match."))
    word = re.search(EMPLOYER_WORDS, text, re.I)
    checks.append(Check(bool(word), "Says it’s about your job", word.group(0) if word else "No employment, salary or wage wording found."))
    ok = all(c.ok for c in checks)
    return Proof("wages" if ok else None, "verified" if ok else "failed", filename, "upload", checks=checks, issuer="Employer letter")
