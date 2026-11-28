"""Turn a bank statement PDF into transactions for the mixed-account classifier.

Owner: Rishabh. Reads the PDF's text layer (no OCR, no AI, nothing leaves the
laptop) and returns rows in the account-transactions shape that
`mixed_accounts.classify_mixed_account` takes.

Supported layouts (picked automatically):

1. Pipe layout, as in `data/samples/SAMPLE_statement_S11.pdf`:

    01/05/2569 08:00 | PromptPay In | From: MS NARI L*** x0888-384 | +45.00 | Bal 20,045.00 | Note: ...

2. Money-in/money-out columns, as in Diya's `data/live-demo/demo0N/personal-account-statement.pdf`:
   one section per month with OPENING BALANCE and CLOSING BALANCE, then

    2026-03-04 PromptPay transfer 750.00 5,600.00

   One amount per line, so money in or out is worked out from the running
   balance. The payer isn't named, so each anonymous transfer ("PromptPay
   transfer") is treated as its own payer, and named descriptions ("Family
   gift", "Salary", "Stock and supplies") are grouped as one counterparty.

Each Thai bank prints statements differently, so a pilot would add one layout
per bank (or use the Bank of Thailand's consent-based data sharing instead).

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


COLUMN_ROW = re.compile(r"^(?P<date>\d{4}-\d{2}-\d{2})\s+(?P<desc>.+?)\s+(?P<amount>[\d,]+\.\d{2})\s+"
                        r"(?P<balance>-?[\d,]+\.\d{2})$")
COLUMN_PERIOD = re.compile(r"(\d{1,2} [A-Za-z]{3} \d{4}) to (\d{1,2} [A-Za-z]{3} \d{4})")
ANONYMOUS = re.compile(r"^(promptpay|qr|transfer|รับโอน|โอนเงิน)( transfer| payment| received| in)?$", re.I)
DESC_KIND = [
    (r"own account|บัญชีตนเอง", "own_account"),
    (r"loan|สินเชื่อ", "lender"),
    (r"bill payment|ชำระค่า", "biller"),
    (r"stock|suppl|shopping|grocery|shop|market|makro|ร้าน", "merchant"),
]


def _column_kind(description: str) -> str:
    for pattern, kind in DESC_KIND:
        if re.search(pattern, description, re.I):
            return kind
    return "personal"


def _long_date(text: str) -> str:
    from datetime import datetime
    return datetime.strptime(text, "%d %b %Y").date().isoformat()


def read_money_columns_text(text: str, vendor_id: str) -> StatementResult:
    """Layout 2: monthly sections, one amount per line, direction from the running balance."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    result = StatementResult([], "Personal account statement (demo layout)", None, None, None, None)
    start = end = opening = closing = balance = None
    month_in = month_out = 0.0
    totals = {}
    pending = None
    breaks = []

    def reconcile_month():
        if opening is None or closing is None:
            result.issues.append("A statement month is missing its opening or closing balance")
        elif balance is None or abs(balance - closing) > 0.005:
            result.issues.append("A month's last balance doesn't match its printed closing balance")
        for label, observed in (("MONEY IN", month_in), ("MONEY OUT", month_out)):
            if label in totals and abs(totals[label] - observed) > 0.005:
                result.issues.append(f"A month's {label.lower()} total differs from the transactions")

    for line in lines:
        period = COLUMN_PERIOD.search(line)
        if period:
            new_start, new_end = (date.fromisoformat(_long_date(value)) for value in period.groups())
            if end is not None:
                reconcile_month()
                if (new_start - end).days != 1:
                    result.issues.append("Monthly statement periods overlap or have a gap")
            if new_end < new_start:
                result.issues.append("A statement period ends before its start")
            start, end = new_start, new_end
            result.period_start = result.period_start or start.isoformat()
            result.period_end = end.isoformat()
            opening = closing = balance = pending = None
            month_in = month_out = 0.0
            totals = {}
            continue
        upper = line.upper()
        if upper in ("OPENING BALANCE", "CLOSING BALANCE", "MONEY IN", "MONEY OUT"):
            pending = upper
            continue
        if pending and re.fullmatch(r"-?[\d,]+\.\d{2}", line):
            value = _money(line)
            if pending == "OPENING BALANCE":
                if result.closing_balance is not None and abs(result.closing_balance - value) > 0.005:
                    result.issues.append("Opening balance differs from the previous month's closing balance")
                balance = opening = value
                if result.opening_balance is None:
                    result.opening_balance = value
            elif pending == "CLOSING BALANCE":
                result.closing_balance = closing = value
            else:
                totals[pending] = value
            pending = None
            continue
        pending = None
        if not re.match(r"^\d{4}-\d{2}-\d{2}\b", line):
            continue
        match = COLUMN_ROW.match(line)
        if not match:
            result.unread_lines += 1
            continue
        amount, row_balance = _money(match["amount"]), _money(match["balance"])
        number = len(result.transactions) + 1
        if balance is not None and abs(balance + amount - row_balance) < 0.005:
            direction = "in"
        elif balance is not None and abs(balance - amount - row_balance) < 0.005:
            direction = "out"
        else:
            breaks.append(number)
            direction = "in" if balance is not None and row_balance > balance else "out"
        try:
            when = date.fromisoformat(match["date"])
        except ValueError:
            when = None
        if when is None or start is None or not (start <= when <= end):
            result.issues.append(f"Row {number} is outside its printed statement period")
        if direction == "in":
            month_in += amount
        else:
            month_out += amount
        balance = row_balance
        description = match["desc"].strip()
        party = (f"{description}#{match['date']}:{number}" if ANONYMOUS.match(description) else description)
        result.transactions.append(dict(
            tx_id=f"{vendor_id}-ST-{number:05d}", vendor_id=vendor_id, date=match["date"],
            direction=direction, amount=amount, counterparty_ref=counterparty_ref(vendor_id, party),
            counterparty_kind=_column_kind(description), memo=description,
        ))
    if start is None:
        result.issues.append("No statement period found")
    else:
        reconcile_month()
    if breaks:
        shown = ", ".join(str(n) for n in breaks[:5]) + ("…" if len(breaks) > 5 else "")
        result.issues.append(f"Balance doesn't follow from the amounts on row(s) {shown}; "
                             "the statement may have been edited")
    if result.opening_balance is None:
        result.issues.append("No opening balance found, so balances can't be checked")
    if result.unread_lines:
        result.issues.append(f"{result.unread_lines} transaction line(s) couldn't be read and were left out")
    return result


def read_any_statement_text(text: str, vendor_id: str) -> StatementResult:
    """Pick the layout from the text, then read it."""
    if re.search(r"^\d{4}-\d{2}-\d{2}\s", text, re.M) and re.search(r"MONEY IN", text, re.I):
        return read_money_columns_text(text, vendor_id)
    return read_statement_text(text, vendor_id)


def read_statement(pdf_bytes: bytes, vendor_id: str) -> StatementResult:
    """Read every page of a statement PDF. Raises ValueError if the file isn't a readable PDF."""
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception as error:  # pypdf raises several types for broken files
        raise ValueError("This file couldn't be opened as a PDF") from error
    if len(text.strip()) < 40:
        raise ValueError("No text found. Upload the PDF from your bank app, not a scan or photo")
    return read_any_statement_text(text, vendor_id)
