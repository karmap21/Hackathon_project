"""A4 payment statement PDF in the VendorCredit design language.

Navy header with the Thai flag stripe, a summary panel, one table per section
with on-time / late / excluded markers, and a sample-data footer on every page.
Colours come from the same OKLCH tokens as the app (views/theme.py).
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from fpdf import FPDF

from views.ledger import Section, summary
from views.theme import oklch_hex

FONT = Path(__file__).resolve().parent.parent / "static" / "fonts" / "Anuphan.ttf"


def _rgb(token: str) -> tuple[int, int, int]:
    h = oklch_hex(token).lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


NAVY, RED, GOLD, INK, INK2, INK3 = (_rgb(t) for t in ("navy", "red", "gold", "ink", "ink-2", "ink-3"))
CREAM, SUNKEN, OK, WAIT, OFF = (_rgb(t) for t in ("canvas", "sunken", "ok", "wait", "off"))
HAIR = (226, 219, 206)
STATUS_COLOR = {"On time": OK, "Counted": OK, "Late": WAIT, "Checking": WAIT, "Excluded": OFF}


def _date_text(value: date) -> str:
    return f"{value.day} {value:%b %Y}"


def format_baht(amount: float) -> str:
    """Keep satang when present and omit trailing .00 for whole baht."""
    return f"฿{amount:,.2f}".removesuffix(".00")


class Statement(FPDF):
    def __init__(self, name: str, kind: str, issued: date):
        super().__init__(format="A4", unit="mm")
        self.who, self.kind, self.issued = name, kind, issued
        self.set_auto_page_break(True, margin=22)
        self.set_margins(16, 16, 16)
        if FONT.exists():
            self.add_font("Anuphan", "", str(FONT), variations={"wght": 400})
            self.add_font("Anuphan", "B", str(FONT), variations={"wght": 650})
            self.family = "Anuphan"
            try:
                self.set_text_shaping(True)  # Thai vowel and tone marks
            except Exception:
                pass
        else:
            self.family = "Helvetica"

    # Navy band + flag stripe on every page
    def header(self):
        self.set_fill_color(*NAVY)
        self.rect(0, 0, 210, 30, "F")
        stripes = [(RED, 1), ((255, 255, 255), 1), (NAVY, 2), ((255, 255, 255), 1), (RED, 1)]
        y = 30
        for color, h in stripes:
            self.set_fill_color(*color)
            self.rect(0, y, 210, h * 0.9, "F")
            y += h * 0.9
        self.set_xy(16, 9)
        self.set_text_color(255, 255, 255)
        self.set_font(self.family, "B", 15)
        self.cell(100, 7, "VendorCredit")
        self.set_xy(16, 17)
        self.set_font(self.family, "", 9.5)
        self.set_text_color(210, 214, 235)
        self.cell(100, 5, "Payment statement · ใบแสดงรายการชำระเงิน")
        self.set_xy(110, 9)
        self.set_font(self.family, "B", 11)
        self.set_text_color(255, 255, 255)
        self.cell(84, 7, self.who, align="R")
        self.set_xy(110, 17)
        self.set_font(self.family, "", 9)
        self.set_text_color(210, 214, 235)
        self.cell(84, 5, self.kind, align="R")
        self.set_y(44)

    def footer(self):
        self.set_y(-14)
        self.set_draw_color(*HAIR)
        self.line(16, self.get_y() - 2, 194, self.get_y() - 2)
        self.set_font(self.family, "", 7.5)
        self.set_text_color(*INK3)
        self.cell(120, 5, f"SAMPLE DATA · Not a real statement · Issued {_date_text(self.issued)} by VendorCredit")
        self.cell(58, 5, f"Page {self.page_no()} of {{nb}}", align="R")

    # Building blocks
    def summary_panel(self, s: dict, score_line: str):
        x0, y0, w, h = 16, self.get_y(), 178, 30
        self.set_fill_color(*CREAM)
        self.set_draw_color(*HAIR)
        self.rect(x0, y0, w, h, "DF", round_corners=True, corner_radius=4)
        cells = [
            ("Credit score", score_line),
            ("Bills paid on time", f"{s['bills_on_time']} of {s['bills_total']}" if s["bills_total"] else "—"),
            ("Verified bills", str(s["bills_total"] + s["housing_total"])),
            ("Business sales", format_baht(s["sales_total"])),
        ]
        cw = w / 4
        for i, (label, value) in enumerate(cells):
            cx = x0 + i * cw
            if i:
                self.line(cx, y0 + 6, cx, y0 + h - 6)
            self.set_xy(cx + 6, y0 + 6)
            self.set_font(self.family, "", 8.5)
            self.set_text_color(*INK2)
            self.cell(cw - 10, 5, label)
            self.set_xy(cx + 6, y0 + 13)
            self.set_font(self.family, "B", 15 if i == 0 else 13)
            self.set_text_color(*(NAVY if i == 0 else INK))
            self.cell(cw - 10, 8, value)
        self.set_xy(x0, y0 + h + 3)
        self.set_font(self.family, "", 8.5)
        self.set_text_color(*INK3)
        period = (f"Evidence months: {s['start']:%b %Y} – {s['end']:%b %Y}. "
                  if s["bills_total"] or s["housing_total"] or s["sales_months"] else "")
        sales_note = f" over {s['sales_months']} months" if s["sales_months"] else ""
        self.multi_cell(178, 4.5, f"{period}Business sales are monthly totals{sales_note}. "
                        "The fixed demo scorecard uses eligible activity in the latest six months.")
        self.ln(4)

    def section(self, sec: Section):
        row_heights = [7 + (4.5 if r.note and r.status in ("Late", "Excluded", "Checking", "Unpaid") else 0)
                       for r in sec.rows]
        # Keep short bill tables together, with their heading and labels.
        required = 26 + sum(row_heights[:3])
        if self.will_page_break(required):
            self.add_page()
        self.ln(3)
        self.set_font(self.family, "B", 12.5)
        self.set_text_color(*INK)
        self.cell(0, 7, sec.title, new_x="LMARGIN", new_y="NEXT")
        self.set_font(self.family, "", 8.5)
        self.set_text_color(*INK3)
        self.cell(0, 4.5, f"{sec.thai} · {sec.blurb}", new_x="LMARGIN", new_y="NEXT")
        self.ln(2)
        def table_header():
            cols = [("Date", 24, "L"), ("Item", 70, "L"), ("Source / payee", 38, "L"),
                    ("Amount", 24, "R"), ("Status", 22, "R")]
            self.set_fill_color(*SUNKEN)
            self.set_font(self.family, "B", 8.5)
            self.set_text_color(*INK2)
            for label, w, al in cols:
                self.cell(w, 7, ("  " + label) if al == "L" else (label + "  "), align=al, fill=True)
            self.ln(7)

        table_header()
        for i, r in enumerate(sec.rows):
            if self.will_page_break(row_heights[i]):
                self.add_page()
                table_header()
            if i % 2:
                self.set_fill_color(252, 249, 243)
                self.rect(16, self.get_y(), 178, 7, "F")
            self.set_font(self.family, "", 8.5)
            self.set_text_color(*INK)
            self.cell(24, 7, "  " + _date_text(r.when))
            self.cell(70, 7, "  " + r.what)
            self.set_text_color(*INK2)
            self.cell(38, 7, "  " + r.payee)
            self.set_text_color(*INK)
            self.cell(24, 7, (format_baht(r.amount) if r.amount is not None else "—") + "  ", align="R")
            self.set_font(self.family, "B", 8.5)
            self.set_text_color(*STATUS_COLOR.get(r.status, INK2))
            self.cell(22, 7, r.status + "  ", align="R")
            self.ln(7)
            if row_heights[i] > 7:
                self.set_font(self.family, "", 7.5)
                self.set_text_color(*INK3)
                self.cell(24, 4.5, "")
                self.cell(154, 4.5, "  " + r.note, new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(*HAIR)
        self.line(16, self.get_y(), 194, self.get_y())
        self.ln(2)


def build_pdf(name: str, kind: str, sections: list[Section], score_line: str, issued: date | None = None,
              *, reasons=(), review_required=False, assets=()) -> bytes:
    pdf = Statement(name, kind, issued or date.today())
    pdf.alias_nb_pages()
    pdf.add_page()
    pdf.summary_panel(summary(sections), score_line)
    pdf.set_font(pdf.family, "B", 12)
    pdf.cell(0, 7, "Business score factors", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(pdf.family, "", 9)
    for reason in reasons:
        pdf.multi_cell(178, 5, str(reason), new_x="LMARGIN", new_y="NEXT")
    if review_required:
        pdf.multi_cell(178, 5, "Manual review requested before any lending decision.", new_x="LMARGIN", new_y="NEXT")
    if assets:
        pdf.ln(3)
        pdf.set_font(pdf.family, "B", 12)
        pdf.cell(0, 7, "Collateral estimates (separate from score)", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font(pdf.family, "", 9)
        for asset in assets:
            value = asset["estimated_value_thb"]
            estimate = f"฿{value:,.0f}" if value is not None else "awaiting evidence"
            status = str(asset["collateral_status"]).replace("_", " ")
            pdf.multi_cell(178, 5, f'{asset["asset_type"]} · {estimate} · {status}', new_x="LMARGIN", new_y="NEXT")
    for sec in sections:
        pdf.section(sec)
    if not sections and not assets:
        pdf.set_font(pdf.family, "", 11)
        pdf.set_text_color(*INK2)
        pdf.multi_cell(0, 6, "No evidence added yet. Add a bill, rent or mortgage payment, or business sales to build a statement.")
    return bytes(pdf.output())
