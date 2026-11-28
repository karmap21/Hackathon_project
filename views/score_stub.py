"""PLACEHOLDER scoring for the UI demo. Not the team's model.

The UI needs something that turns a list of evidence into a score so every
screen state can be designed and demoed. Replace `score()` with the backend's
scorer when it lands; the screens only read the `ScoreResult` fields.
"""
from __future__ import annotations

from dataclasses import dataclass, field

MIN_ITEMS = 2           # verified pieces of evidence needed for a first score
BASE = 450
FLOOR, CEIL = 300, 850

# id: (group, title, thai, sample detail, points, status, material icon, reason when counted)
CATALOGUE: dict[str, tuple] = {
    "elec": ("Bills", "Electricity bill", "ค่าไฟฟ้า", "MEA · 12 of 12 months paid on time",
             38, "verified", ":material/bolt:", "12 months of on-time electricity payments"),
    "water": ("Bills", "Water bill", "ค่าน้ำประปา", "MWA · 12 of 12 months paid on time",
              22, "verified", ":material/water_drop:", "12 months of on-time water payments"),
    "phone": ("Bills", "Mobile phone bill", "ค่าโทรศัพท์", "Postpaid plan · 18 months on time",
              26, "verified", ":material/smartphone:", "18 months of on-time phone payments"),
    "rent": ("Housing", "Rent payments", "ค่าเช่า", "Shophouse rent · 24 months, 1 late",
             48, "verified", ":material/home:", "24 months of rent, only 1 late"),
    "mortgage": ("Housing", "Mortgage payments", "ค่าผ่อนบ้าน", "Condo loan · 36 months on time",
                 60, "verified", ":material/real_estate_agent:", "36 months of on-time mortgage payments"),
    "receipts": ("Income", "PromptPay QR sales", "ยอดขายผ่าน QR", "6 months · 182 business sales qualified · about ฿26,100 a month",
                 52, "verified", ":material/qr_code_2:", "6 months of steady business sales"),
    "motorbike": ("Collateral", "Motorbike registration book", "เล่มทะเบียนรถ", "125cc scooter · in your name, no loan on it",
                  20, "verified", ":material/two_wheeler:", "A motorbike you own outright"),
    "gold": ("Collateral", "Gold savings", "ทองคำ", "Gold shop receipt · 2 baht weight",
             15, "verified", ":material/savings:", "Gold savings you can show"),
    "land": ("Collateral", "Land title deed", "โฉนดที่ดิน", "Chanote · ownership being checked",
             0, "checking", ":material/landscape:", ""),
    "suppliers": ("Income", "Payments to suppliers", "จ่ายเงินให้ร้านค้าและซัพพลายเออร์",
                  "PromptPay history · regular payments to businesses", 18, "verified", ":material/storefront:",
                  "Regular payments to suppliers show an active business"),
    "wages": ("Income", "Verified wages", "ค่าจ้างที่ยืนยันแล้ว", "Regular pay from an employer you confirmed with a letter",
              30, "verified", ":material/badge:", "Regular pay from an employer you confirmed"),
    "transfer": ("Income", "Transfer from a relative", "เงินโอนจากญาติ", "PromptPay transfer · ฿5,000 from family",
                 0, "rejected", ":material/swap_horiz:", ""),
    "water_other": ("Bills", "Water bill (landlord’s name)", "ค่าน้ำ (ชื่อเจ้าของบ้าน)",
                    "Name on the bill does not match yours",
                    0, "rejected", ":material/water_drop:", ""),
}
GROUPS = ["Bills", "Housing", "Income", "Collateral"]
UPLOADABLE = ["elec", "water", "phone", "rent", "mortgage", "receipts", "suppliers", "transfer", "motorbike", "gold", "land"]

# Shown for evidence that does not (yet) count, keyed by evidence id
NOTES = {
    "land": "We’re checking ownership. It will count once confirmed.",
    "water_other": "Not counted. Ask your landlord for a signed letter, or add your rent receipts instead.",
    "transfer": "A personal transfer, not a business sale, so it’s left out and your score stays the same.",
}

PERSONAS = {
    "somchai": dict(name="Somchai", kind="Noodle stall owner · Bang Rak", initial="S",
                    evidence=["elec", "phone", "receipts"]),
    "nok": dict(name="Nok", kind="Delivery rider · Lat Phrao", initial="N",
                evidence=["phone", "elec", "water_other"]),
    "new": dict(name="there", kind="New to VendorCredit", initial="?", evidence=[]),
    # Diya's live-demo upload packs: start empty, build the score from data/live-demo/demo0N PDFs
    "demo01": dict(name="Mali", kind="Food stall and kitchen work", initial="M", evidence=[]),
    "demo02": dict(name="Niran", kind="Repair shop and contract shifts", initial="N", evidence=[]),
    "demo03": dict(name="Pim", kind="Sewing and alterations", initial="P", evidence=[]),
}


@dataclass
class ScoreResult:
    score: int | None
    band: str | None          # A/B/C/D
    band_label: str | None    # Excellent/Good/Fair/Building
    counted: list[str] = field(default_factory=list)
    contributions: list[tuple[str, int]] = field(default_factory=list)  # (id, points) desc
    needed: int = 0           # more verified items needed for a first score


def band_of(s: int) -> tuple[str, str]:
    if s >= 750:
        return "A", "Excellent"
    if s >= 650:
        return "B", "Good"
    if s >= 550:
        return "C", "Fair"
    return "D", "Building"


def score(evidence: list[str], on_time: dict[str, float] | None = None) -> ScoreResult:
    """`on_time` maps a bill's evidence id to its share of payments made by the due date (from the proof).
    Placeholder rule: a bill's points scale with that share, so late or unpaid bills count for less.
    Yash's scorer replaces this, reading verify.bill_rows()."""
    on_time = on_time or {}
    counted = [e for e in evidence if CATALOGUE[e][5] == "verified"]
    if len(counted) < MIN_ITEMS:
        return ScoreResult(None, None, None, counted, [], MIN_ITEMS - len(counted))
    contrib = sorted(((e, round(CATALOGUE[e][4] * on_time.get(e, 1.0))) for e in counted), key=lambda x: -x[1])
    s = max(FLOOR, min(CEIL, BASE + sum(p for _, p in contrib)))
    b, label = band_of(s)
    return ScoreResult(s, b, label, counted, contrib, 0)
