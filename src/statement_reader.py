"""Turn a bank statement PDF into transactions for the mixed-account classifier.

Owner: Rishabh. Reads the PDF's text layer (no OCR, no AI, nothing leaves the
laptop) and returns rows in the account-transactions shape that
`mixed_accounts.classify_mixed_account` takes.

Supported layout: one transaction per line,

    01/05/2569 08:00 | PromptPay In | From: MS NARI L*** x0888-384 | +45.00 | Bal 20,045.00 | Note: ...

which is the layout of `data/samples/SAMPLE_statement_S11.pdf`. Each Thai bank
prints statements differently, so a pilot would add one layout per bank (or
use the Bank of Thailand's consent-based data sharing instead of PDFs).

Privacy: counterparty names and account numbers are already masked by the
bank. They are hashed per shop into `counterparty_ref` and then dropped. The
account holder's name is not returned.

Checks while reading:
- every row's balance must follow from the previous balance and the amount,
  and the last balance must equal the printed closing balance. A break means
  the statement may have been edited, so it is reported as an issue
- rows dated outside the statement period are reported
- lines that start with a date but can't be read are counted, never guessed
"""
from __future__ import annotations

import hashlib
import io
import re
from dataclasses import dataclass, field
from datetime import date

from pypdf import PdfReader

LINE = re.compile(
    r"^(?P<date>\d{1,2}/\d{1,2}/\d{4})\s+(?P<time>\d{1,2}:\d{2})\s*\|\s*(?P<type>[^|]+?)\s*\|\s*"
    r"(?:From|To|จาก|ถึง):\s*(?P<party>[^|]+?)\s*\|\s*(?P<amount>[+-][\d,]+\.\d{2})\s*\|\s*"
    r"(?:Bal|คงเหลือ)\s*(?P<balance>-?[\d,]+\.\d{2})(?:\s*\|\s*(?:Note|บันทึก):\s*(?P<memo>.*))?$")
STARTS_WITH_DATE = re.compile(r"^\d{1,2}/\d{1,2}/\d{4}\b")
PERIOD = re.compile(r"(?:Statement period|รอบรายการ):?\s*(\d{1,2}/\d{1,2}/\d{4})\s*-\s*(\d{1,2}/\d{1,2}/\d{4})")
OPENING = re.compile(r"(?:Opening balance|ยอดยกมา)\s*(?:THB)?\s*(-?[\d,]+\.\d{2})")
CLOSING = re.compile(r"(?:Closing balance|ยอดยกไป)\s*(?:THB)?\s*(-?[\d,]+\.\d{2})")
ISSUER = re.compile(r"Issuer:\s*(.+)")

# statement transaction type -> counterparty_kind (direction comes from the sign)
TYPE_KIND = [
    (r"own account|บัญชีตนเอง", "own_account"),
    (r"loan|สินเชื่อ", "lender"),
    (r"bill payment|ชำระค่า", "biller"),
    (r"qr payment|business transfer|merchant|ร้านค้า", "merchant"),
    (r"promptpay|transfer|โอน", "personal"),
    (r"cash deposit|atm|ฝากเงินสด|ถอนเงินสด", "own_account"),  # cash: source unknown, kept neutral
]


@dataclass
class StatementResult:
    transactions: list[dict]
    issuer: str | None
    period_start: str | None
    period_end: str | None
    opening_balance: float | None
    closing_balance: float | None
    unread_lines: int = 0
    issues: list[str] = field(default_factory=list)

    @property
    def trustworthy(self) -> bool:
        """False when balances break or lines couldn't be read: send to a reviewer."""
        return not self.issues and self.unread_lines == 0


def _iso(text: str) -> str:
    day, month, year = (int(part) for part in text.split("/"))
    return date(year - 543 if year > 2400 else year, month, day).isoformat()


def _money(text: str) -> float:
    return float(text.replace(",", ""))


def _kind(tx_type: str) -> str:
    for pattern, kind in TYPE_KIND:
        if re.search(pattern, tx_type, re.I):
            return kind
    return "personal"


def counterparty_ref(vendor_id: str, masked_party: str) -> str:
    """Stable pseudonymous ID for a counterparty within one shop. The masked name is not kept."""
    normalised = re.sub(r"\s+", " ", masked_party.strip().upper())
    return "CP-" + hashlib.sha256(f"{vendor_id}|{normalised}".encode()).hexdigest()[:12]


def read_statement_text(text: str, vendor_id: str) -> StatementResult:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    joined = "\n".join(lines)
    period = PERIOD.search(joined)
    opening = OPENING.search(joined)
    closing = CLOSING.search(joined)
    issuer = ISSUER.search(joined)
    result = StatementResult(
        transactions=[], issuer=issuer.group(1).strip() if issuer else None,
        period_start=_iso(period.group(1)) if period else None,
        period_end=_iso(period.group(2)) if period else None,
        opening_balance=_money(opening.group(1)) if opening else None,
        closing_balance=_money(closing.group(1)) if closing else None,
    )
    balance = result.opening_balance
    breaks = []
    for line in lines:
        if not STARTS_WITH_DATE.match(line):
            continue
        match = LINE.match(line)
        if not match:
            result.unread_lines += 1
            continue
        amount = _money(match["amount"])
        row_balance = _money(match["balance"])
        when = _iso(match["date"])
        number = len(result.transactions) + 1
        if balance is not None and abs(balance + amount - row_balance) > 0.005:
            breaks.append(number)
        balance = row_balance
        if result.period_start and not (result.period_start <= when <= result.period_end):
            result.issues.append(f"Row {number} is dated {when}, outside the statement period")
        result.transactions.append(dict(
            tx_id=f"{vendor_id}-ST-{number:05d}", vendor_id=vendor_id, date=when,
            direction="in" if amount > 0 else "out", amount=abs(amount),
            counterparty_ref=counterparty_ref(vendor_id, match["party"]),
            counterparty_kind=_kind(match["type"]), memo=(match["memo"] or "").strip(),
        ))
    if breaks:
        shown = ", ".join(str(n) for n in breaks[:5]) + ("…" if len(breaks) > 5 else "")
        result.issues.append(f"Balance doesn't follow from the amounts on row(s) {shown}; "
                             "the statement may have been edited")
    if result.closing_balance is not None and balance is not None and abs(balance - result.closing_balance) > 0.005:
        result.issues.append("The last balance doesn't match the printed closing balance")
    if result.opening_balance is None:
        result.issues.append("No opening balance found, so balances can't be checked")
    if result.unread_lines:
        result.issues.append(f"{result.unread_lines} transaction line(s) couldn't be read and were left out")
    return result


def read_statement(pdf_bytes: bytes, vendor_id: str) -> StatementResult:
    """Read every page of a statement PDF. Raises ValueError if the file isn't a readable PDF."""
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception as error:  # pypdf raises several types for broken files
        raise ValueError("This file couldn't be opened as a PDF") from error
    if len(text.strip()) < 40:
        raise ValueError("No text found. Upload the PDF from your bank app, not a scan or photo")
    return read_statement_text(text, vendor_id)
