"""Design tokens, global CSS and icons for VendorCredit.

The palette is authored in OKLCH. CSS uses the OKLCH values directly;
Plotly needs sRGB, so `oklch_hex` converts the same tokens.
"""
from __future__ import annotations

import math

import streamlit as st

# ── Palette (OKLCH: lightness %, chroma, hue) ────────────────────────────
TOKENS = {
    "canvas": (98.6, 0.004, 250),     # page ground
    "surface": (100, 0, 0),           # raised panels
    "sunken": (96.4, 0.007, 255),     # wells, chart ground, tracks
    "ink": (23, 0.025, 260),          # primary text
    "ink-2": (44, 0.022, 260),        # secondary text  (≈7.9:1 on canvas)
    "ink-3": (54, 0.02, 260),         # tertiary/meta   (≈5.4:1 on canvas)
    "accent": (47, 0.17, 262),        # trust blue: actions, selection, data
    "accent-soft": (94, 0.03, 262),
    "offer": (50, 0.12, 155),         # illustrative offer
    "offer-soft": (95, 0.035, 155),
    "review": (52, 0.12, 65),         # manual review (amber-brown text)
    "review-soft": (95.5, 0.045, 80),
    "stop": (51, 0.16, 25),           # no offer
    "stop-soft": (95.5, 0.025, 25),
    "pending": (50, 0.03, 260),       # insufficient history
    "pending-soft": (95, 0.008, 260),
}


def _oklch_to_srgb(l: float, c: float, h: float) -> tuple[int, int, int]:
    l /= 100
    a, b = c * math.cos(math.radians(h)), c * math.sin(math.radians(h))
    l_ = (l + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (l - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (l - 0.0894841775 * a - 1.2914855480 * b) ** 3
    lin = (
        4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
        -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
        -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_,
    )

    def enc(x: float) -> int:
        x = min(max(x, 0.0), 1.0)
        x = 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
        return round(x * 255)

    return tuple(enc(v) for v in lin)  # type: ignore[return-value]


def oklch_hex(name: str) -> str:
    r, g, b = _oklch_to_srgb(*TOKENS[name])
    return f"#{r:02x}{g:02x}{b:02x}"


def oklch_css(name: str) -> str:
    l, c, h = TOKENS[name]
    return f"oklch({l}% {c} {h})"


# ── Icons (Lucide-style, drawn at 24px grid) ─────────────────────────────
_ICON_PATHS = {
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "up": '<path d="M7 17 17 7"/><path d="M7 7h10v10"/>',
    "down": '<path d="M7 7l10 10"/><path d="M17 7v10H7"/>',
    "flag": '<path d="M4 22V4"/><path d="M4 4h13l-2 4 2 4H4"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "stop": '<circle cx="12" cy="12" r="9"/><path d="M8 12h8"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 8h.01"/>',
    "arrow": '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
    "doc": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/><path d="M9 13h6"/><path d="M9 17h4"/>',
    "shield": '<path d="M12 3 5 6v6c0 4.5 3 7.5 7 9 4-1.5 7-4.5 7-9V6z"/>',
}


def icon(name: str, size: int = 18, stroke: float = 2.0, label: str | None = None) -> str:
    """Inline SVG. Stroke 2.0 pairs with 500–600 weight text, 1.75 with 400."""
    aria = f'role="img" aria-label="{label}"' if label else 'aria-hidden="true"'
    return (
        f'<svg class="vc-icon" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="{stroke}" stroke-linecap="round" '
        f'stroke-linejoin="round" {aria}>{_ICON_PATHS[name]}</svg>'
    )


# ── Global stylesheet ────────────────────────────────────────────────────
def _vars() -> str:
    return "\n".join(f"  --{k}: {oklch_css(k)};" for k in TOKENS)


CSS = """
<style>
:root {
%(vars)s
  --hair: rgb(15 23 42 / 0.10);
  --hair-strong: rgb(15 23 42 / 0.16);
  --font: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Inter", "Segoe UI", Roboto,
          "Helvetica Neue", "Sukhumvit Set", "Thonburi", "Noto Sans Thai", sans-serif;
  --font-thai: "Sukhumvit Set", "Thonburi", "Noto Sans Thai", "Leelawadee UI", sans-serif;
  /* Radii: nested radius = outer − padding */
  --r-panel: 22px;
  --pad-panel: 22px;
  --r-control: 14px;
  --pad-control: 4px;
  --r-thumb: 10px;          /* 14 − 4 */
  --r-chip: 999px;
  --shadow: 0 1px 2px rgb(15 23 42 / 0.05), 0 8px 24px -12px rgb(15 23 42 / 0.14);
}

html, body, .stApp { font-family: var(--font); color: var(--ink); background: var(--canvas); }
.stApp { min-height: 100dvh; }
::selection { background: var(--accent-soft); color: var(--ink); }
*:focus-visible { outline: 3px solid var(--accent) !important; outline-offset: 2px; border-radius: 8px; }
* { scrollbar-color: var(--hair-strong) transparent; scrollbar-width: thin; }

/* Streamlit chrome off for the demo */
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"] { display: none !important; }
[data-testid="stHeader"] { background: transparent; height: 0; }
.block-container { max-width: 1080px; padding: 1.25rem 1rem 4rem !important; }
@media (min-width: 720px) { .block-container { padding: 2rem 2rem 5rem !important; } }

/* Type */
h1, h2, h3, h4, p, li { font-family: var(--font); }
.vc-num { font-variant-numeric: tabular-nums; letter-spacing: -0.01em; }
.vc-th { font-family: var(--font-thai); font-weight: 400; color: var(--ink-3);
         font-size: 0.82rem; letter-spacing: 0; display: block; margin-top: 2px; }
.vc-icon { flex: none; vertical-align: -3px; }

/* App bar */
.vc-bar { display: flex; align-items: center; justify-content: space-between; gap: 12px;
          margin: 0 0 14px; }
.vc-brand { display: flex; align-items: center; gap: 10px; font-weight: 650; font-size: 1.08rem;
            letter-spacing: -0.01em; }
.vc-mark { width: 30px; height: 30px; border-radius: 9px; display: grid; place-items: center;
           color: white; background: linear-gradient(135deg in oklch, var(--accent), oklch(55%% 0.14 200)); }
.vc-synth { font-size: 0.75rem; font-weight: 550; color: var(--ink-2); border: 1px solid var(--hair-strong);
            border-radius: var(--r-chip); padding: 3px 10px; white-space: nowrap; }

/* Store header */
.vc-store { margin: 10px 0 14px; }
.vc-store h1 { font-size: 1.75rem; line-height: 1.15; font-weight: 700; letter-spacing: -0.025em;
               margin: 0; padding: 0; }
.vc-store .vc-meta { color: var(--ink-2); font-size: 0.95rem; margin-top: 4px; }
@media (min-width: 720px) { .vc-store h1 { font-size: 2.25rem; } }

/* Status chip: icon + word, never colour alone */
.vc-chip { display: inline-flex; align-items: center; gap: 6px; font-weight: 600; font-size: 0.85rem;
           border-radius: var(--r-chip); padding: 4px 11px 4px 9px; white-space: nowrap; }
.vc-chip.offer   { color: var(--offer);   background: var(--offer-soft); }
.vc-chip.review  { color: var(--review);  background: var(--review-soft); }
.vc-chip.stop    { color: var(--stop);    background: var(--stop-soft); }
.vc-chip.pending { color: var(--pending); background: var(--pending-soft); }

/* Panels */
.vc-panel, [class*="st-key-panel"] { background: var(--surface); border: 1px solid var(--hair); border-radius: var(--r-panel);
            padding: var(--pad-panel); box-shadow: var(--shadow); margin-bottom: 0; }
.vc-panel h2, [class*="st-key-panel"] h2 { font-size: 1.05rem; font-weight: 650; letter-spacing: -0.01em; margin: 0 0 12px; padding: 0; }

[class*="st-key-panel"] { gap: 10px; }
[class*="st-key-panel"] [data-testid="stMarkdownContainer"] h2 { margin-bottom: 0; }

/* The offer equation: the signature element */
.vc-eq { display: grid; grid-template-columns: 1fr; gap: 0; }
.vc-eq-step { padding: 14px 0; border-top: 1px solid var(--hair); }
.vc-eq-step:first-child { border-top: 0; padding-top: 2px; }
.vc-eq-label { font-size: 0.9rem; font-weight: 550; color: var(--ink-2); }
.vc-eq-value { font-size: 2.15rem; font-weight: 700; letter-spacing: -0.03em; line-height: 1.1; margin: 4px 0 2px; }
.vc-eq-value small { font-size: 1rem; font-weight: 550; color: var(--ink-2); letter-spacing: 0; margin-left: 4px; }
.vc-eq-note { font-size: 0.88rem; color: var(--ink-2); }
.vc-eq-step.hero .vc-eq-value { color: var(--accent); font-size: 2.6rem; }
.vc-eq-arrow { display: none; color: var(--ink-3); }
@media (min-width: 720px) {
  .vc-eq { grid-template-columns: 1fr auto 1fr auto 1.15fr; align-items: start; gap: 18px; }
  .vc-eq-step { border-top: 0; padding: 0; }
  .vc-eq-arrow { display: block; padding-top: 34px; }
}
.vc-verdict { display: flex; gap: 10px; align-items: flex-start; margin-top: 16px; padding-top: 14px;
              border-top: 1px solid var(--hair); font-weight: 550; }
.vc-verdict .vc-icon { color: var(--offer); margin-top: 1px; }

/* Outcome (non-offer) */
.vc-outcome h3 { font-size: 1.35rem; font-weight: 700; letter-spacing: -0.02em; margin: 10px 0 6px; padding: 0; }
.vc-outcome p { color: var(--ink-2); font-size: 1rem; line-height: 1.5; margin: 0; max-width: 62ch; }
.vc-next { display: flex; gap: 10px; align-items: flex-start; margin-top: 16px; padding: 14px 16px;
           background: var(--sunken); border-radius: calc(var(--r-panel) - 10px); font-weight: 400; line-height: 1.45; }
.vc-next .vc-icon { color: var(--accent); margin-top: 2px; }

/* Reasons */
.vc-reasons { list-style: none; margin: 0; padding: 0; }
.vc-reasons li { display: flex; gap: 12px; align-items: flex-start; padding: 12px 0; margin: 0;
                 border-top: 1px solid var(--hair); line-height: 1.45; font-size: 1rem; }
.vc-reasons li:first-child { border-top: 0; padding-top: 0; }
.vc-reasons .vc-dot { width: 28px; height: 28px; border-radius: 9px; display: grid; place-items: center; flex: none; }
.vc-dot.pos { color: var(--offer); background: var(--offer-soft); }
.vc-dot.neg { color: var(--stop); background: var(--stop-soft); }
.vc-dot.neu { color: var(--ink-2); background: var(--sunken); }
.vc-dot.flag { color: var(--review); background: var(--review-soft); }

/* Score scale */
.vc-score { display: flex; align-items: baseline; gap: 10px; }
.vc-score b { font-size: 2.1rem; font-weight: 700; letter-spacing: -0.03em; }
.vc-score span { color: var(--ink-2); font-weight: 550; }
.vc-scale { position: relative; display: grid; grid-template-columns: 250fr 100fr 100fr 100fr; gap: 3px; margin: 12px 0 6px; }
.vc-scale i { height: 8px; border-radius: 4px; background: var(--sunken); }
.vc-scale i.on { background: var(--accent); }
.vc-scale-labels { display: grid; grid-template-columns: 250fr 100fr 100fr 100fr; gap: 3px;
                   font-size: 0.75rem; color: var(--ink-3); font-weight: 550; }

/* Basis line */
.vc-basis { display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: 0.82rem; color: var(--ink-3); margin-top: 14px; }
.vc-basis b { color: var(--ink-2); font-weight: 600; }

/* Definition grid (lender summary, terms) */
.vc-dl { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0; margin: 0; }
.vc-dl > div { padding: 12px 14px 12px 0; border-top: 1px solid var(--hair); }
.vc-dl dt { font-size: 0.8rem; color: var(--ink-2); font-weight: 550; }
.vc-dl dd { margin: 3px 0 0; font-size: 1.2rem; font-weight: 650; letter-spacing: -0.015em; }
@media (min-width: 720px) { .vc-dl.four { grid-template-columns: repeat(4, minmax(0, 1fr)); } }

/* Collateral rows */
.vc-assets { list-style: none; margin: 0; padding: 0; }
.vc-assets li { display: grid; grid-template-columns: 1fr auto; gap: 4px 12px; padding: 12px 0;
                border-top: 1px solid var(--hair); margin: 0; }
.vc-assets li:first-child { border-top: 0; padding-top: 0; }
.vc-assets .t { font-weight: 600; }
.vc-assets .m { grid-column: 1 / -1; font-size: 0.85rem; color: var(--ink-2); }

/* Profile preview */
.vc-profile { font-family: ui-monospace, "SF Mono", Menlo, monospace; font-size: 0.8rem; line-height: 1.55;
              white-space: pre-wrap; background: var(--sunken); border-radius: calc(var(--r-panel) - 10px);
              padding: 14px 16px; color: var(--ink); margin: 0 0 12px; max-height: 340px; overflow: auto; }

/* Streamlit widgets: tune to the system */
[data-testid="stWidgetLabel"] p { font-weight: 600 !important; color: var(--ink-2) !important; font-size: 0.85rem !important; }
div[data-baseweb="select"] > div { border-radius: var(--r-control) !important; border-color: var(--hair-strong) !important;
                                   min-height: 48px; font-size: 1rem; background: var(--surface) !important; }
.stButton > button, .stDownloadButton > button {
  border-radius: var(--r-control); min-height: 48px; font-weight: 600; font-size: 1rem;
  border: 1px solid var(--hair-strong); background: var(--surface); color: var(--ink);
  transition: background-color 160ms ease-out, border-color 160ms ease-out, transform 120ms ease-out; }
.stButton > button:hover, .stDownloadButton > button:hover { border-color: var(--accent); color: var(--accent); background: var(--surface); }
.stButton > button:active, .stDownloadButton > button:active { transform: scale(0.985); }
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
  background: var(--accent); border-color: transparent; color: white; }
.stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover { background: oklch(42%% 0.17 262); color: white; }
[data-testid="stExpander"] details { border-radius: var(--r-control); border: 1px solid var(--hair) !important; background: var(--surface); }
[data-testid="stExpander"] summary { font-weight: 600; min-height: 48px; }

/* Segmented control (workspace switch). Track 14px, padding 4px, thumb 10px */
.st-key-workspace, .st-key-workspace [data-testid="stButtonGroup"] { width: 100%% !important; }
.st-key-workspace [role="radiogroup"] { display: flex; width: 100%%; gap: 2px; background: var(--sunken);
  border-radius: var(--r-control); padding: var(--pad-control); border: 1px solid var(--hair); }
.st-key-workspace button { flex: 1; border-radius: var(--r-thumb) !important; border: 0 !important; min-height: 42px;
  background: transparent !important; color: var(--ink-2) !important; box-shadow: none !important;
  transition: background-color 180ms ease-out, color 180ms ease-out, box-shadow 180ms ease-out; }
.st-key-workspace button p { font-weight: 600; font-size: 0.98rem; }
.st-key-workspace button[aria-checked="true"] { background: var(--surface) !important; color: var(--ink) !important;
  box-shadow: 0 1px 2px rgb(15 23 42 / 0.10), 0 2px 8px -2px rgb(15 23 42 / 0.12) !important; }
.st-key-workspace button:hover:not([aria-checked="true"]) { color: var(--ink) !important; }

/* Applicant list buttons (lender) */
.st-key-applist { gap: 8px; }
.st-key-applist .stButton > button { justify-content: flex-start; text-align: left; padding: 10px 16px; min-height: 60px; }
.st-key-applist .stButton > button div, .st-key-applist .stButton > button p { text-align: left; justify-content: flex-start; }
.st-key-applist .stButton > button p { font-size: 1rem; line-height: 1.35; margin: 0; }
.st-key-applist .stButton > button p + p, .st-key-applist .stButton > button br + * { font-size: 0.86rem; }

/* Section headings outside panels */
.vc-section h2 { font-size: 1.15rem; font-weight: 700; letter-spacing: -0.015em; margin: 6px 0 2px; padding: 0; }

/* Streamlit's own text: use the system face everywhere */
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
button, input, textarea, [data-baseweb], [data-testid="stExpander"] summary {
  font-family: var(--font) !important; }
[data-testid="stMarkdownContainer"] p { font-size: 1rem; }
[data-testid="stVerticalBlock"] { gap: 0.85rem; }
.vc-dl dd.sm { font-size: 0.98rem; line-height: 1.35; }
</style>
"""


def inject_css() -> None:
    st.markdown(CSS % {"vars": _vars()}, unsafe_allow_html=True)
