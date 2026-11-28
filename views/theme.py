"""Design tokens, global CSS and icons for Soi Score.

Palette authored in OKLCH, drawn from the Thai flag (deep navy, flag red,
white) plus temple gold for the score. Anuphan (Cadson Demak, Thai + Latin)
is self-hosted from ./static so the demo works offline.
"""
from __future__ import annotations

import math

import streamlit as st

TOKENS = {
    "canvas": (96.4, 0.019, 84),      # warm cream page ground
    "surface": (100, 0, 0),
    "sunken": (94.3, 0.016, 82),      # warm wells and icon tiles on white
    "ink": (21, 0.035, 280),          # navy-black text
    "ink-2": (46, 0.025, 280),        # secondary text (≈7:1 on canvas)
    "ink-3": (55, 0.02, 280),         # meta text (≈5:1 on white)
    "navy": (29, 0.085, 282),         # flag blue: hero card, primary pills
    "navy-2": (36, 0.09, 282),        # pressed/hover navy
    "red": (50, 0.19, 20),            # flag red: brand accent
    "red-soft": (95, 0.03, 20),
    "gold": (83, 0.145, 85),          # temple gold: score on navy
    "gold-ink": (50, 0.11, 75),       # gold for text on white
    "ok": (51, 0.12, 155),
    "ok-soft": (95, 0.04, 155),
    "wait": (52, 0.11, 65),
    "wait-soft": (95.5, 0.045, 80),
    "off": (50, 0.02, 280),
    "off-soft": (94.5, 0.006, 280),
    # Score ring: bad → medium → good, bright enough to glow on navy
    "ring-red": (64, 0.21, 25),
    "ring-orange": (74, 0.17, 55),
    "ring-yellow": (86, 0.16, 92),
    "ring-green": (76, 0.18, 148),
}


def _oklch_to_srgb(l: float, c: float, h: float) -> tuple[int, int, int]:
    l /= 100
    a, b = c * math.cos(math.radians(h)), c * math.sin(math.radians(h))
    l_ = (l + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (l - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (l - 0.0894841775 * a - 1.2914855480 * b) ** 3
    lin = (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
           -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
           -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)

    def enc(x: float) -> int:
        x = min(max(x, 0.0), 1.0)
        return round((12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055) * 255)

    return tuple(enc(v) for v in lin)  # type: ignore[return-value]


def oklch_hex(name: str) -> str:
    return "#%02x%02x%02x" % _oklch_to_srgb(*TOKENS[name])


def oklch_css(name: str) -> str:
    l, c, h = TOKENS[name]
    return f"oklch({l}% {c} {h})"


_ICON_PATHS = {
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "x": '<circle cx="12" cy="12" r="9"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/>',
    "up": '<path d="M7 17 17 7"/><path d="M8 7h9v9"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 8h.01"/>',
}


def icon(name: str, size: int = 18, stroke: float = 2.0, label: str | None = None) -> str:
    """Inline SVG. Stroke 2.0 pairs with 500–600 weight text, 1.75 with 400."""
    aria = f'role="img" aria-label="{label}"' if label else 'aria-hidden="true"'
    return (f'<svg class="vc-icon" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="{stroke}" stroke-linecap="round" '
            f'stroke-linejoin="round" {aria}>{_ICON_PATHS[name]}</svg>')


# Faint repeating "เครดิต CREDIT" texture for the hero card
_PATTERN = (
    "url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='240' height='120'>"
    "<g transform='rotate(-14 120 60)' font-family='Anuphan, sans-serif' font-size='26' font-weight='700' "
    "fill='white' fill-opacity='0.05'><text x='-20' y='40'>เครดิต CREDIT เครดิต</text>"
    "<text x='-80' y='100'>CREDIT เครดิต CREDIT</text></g></svg>\")"
)

CSS = """
<style>
@font-face { font-family: "Anuphan"; font-weight: 100 700; font-display: swap;
  src: url("app/static/fonts/anuphan-thai.woff2") format("woff2");
  unicode-range: U+02D7, U+0303, U+0331, U+0E01-0E5B, U+200C-200D, U+25CC; }
@font-face { font-family: "Anuphan"; font-weight: 100 700; font-display: swap;
  src: url("app/static/fonts/anuphan-latin-ext.woff2") format("woff2");
  unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF; }
@font-face { font-family: "Anuphan"; font-weight: 100 700; font-display: swap;
  src: url("app/static/fonts/anuphan-latin.woff2") format("woff2");
  unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD; }
@property --vc-n { syntax: "<integer>"; inherits: false; initial-value: 0; }
@property --vc-fill { syntax: "<angle>"; inherits: true; initial-value: 0deg; }

:root {
%(vars)s
  --hair: rgb(70 50 20 / 0.09);
  --hair-strong: rgb(70 50 20 / 0.15);
  /* Warm, layered elevation so white tiles lift off the cream */
  --lift: 0 1px 2px rgb(70 50 20 / 0.06), 0 4px 10px -4px rgb(70 50 20 / 0.08), 0 18px 36px -18px rgb(70 50 20 / 0.22);
  --lift-sm: 0 1px 2px rgb(70 50 20 / 0.06), 0 8px 20px -12px rgb(70 50 20 / 0.20);
  --font: "Anuphan", -apple-system, BlinkMacSystemFont, "Sukhumvit Set", "Thonburi", "Noto Sans Thai", sans-serif;
  /* Radii. Nested radius = outer − padding */
  --r-card: 28px; --pad-card: 22px;
  --r-row: 20px;  --pad-row: 10px;
  --r-tile: 10px;                     /* 20 − 10: icon tile inside a row */
  --r-pill: 999px;
  --ease: cubic-bezier(0.16, 1, 0.3, 1);
  --spring: cubic-bezier(0.34, 1.3, 0.64, 1);
}

html, body, .stApp { font-family: var(--font); color: var(--ink); background: var(--canvas); }
.stApp { min-height: 100dvh; }
::selection { background: var(--gold); color: var(--navy); }
*:focus-visible { outline: 3px solid var(--red) !important; outline-offset: 2px; }
* { scrollbar-color: var(--hair-strong) transparent; scrollbar-width: thin; }
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p, button, input, [data-baseweb] {
  font-family: var(--font) !important; }
.vc-num { font-variant-numeric: tabular-nums; }
.vc-icon { flex: none; }
.vc-th { font-weight: 400; color: var(--ink-3); font-size: 0.85rem; }

/* Chrome off; phone-width column */
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], [data-testid="stHeader"] { display: none !important; }
.block-container { max-width: 480px; padding: 18px 18px calc(112px + env(safe-area-inset-bottom)) !important; }
[data-testid="stVerticalBlock"] { gap: 16px; }
/* Streamlit pulls every markdown block up by -16px (meant for bare paragraphs). Our blocks are HTML tiles,
   so cancel it, otherwise the 16px gap collapses to 0 and tiles touch. */
[data-testid="stMarkdownContainer"]:has([class*="vc-"]) { margin-bottom: 0 !important; }

/* Header */
/* Frame the right-hand ring from the 384 × 144 banner. */
.soi-home-logo { display: block; flex: none; width: 48px; height: 48px; border-radius: 50%%;
  background: url("app/static/branding/soi-score-home.png") -218px -34px / 288px 108px no-repeat; }
.soi-credits { text-align: center; border-top: 1px solid var(--hair); padding: 18px 0 4px;
  color: var(--ink-2); font-size: 0.88rem; }
.soi-credits img { display: block; width: min(256px, 100%%); height: auto; margin: 0 auto; border-radius: 10px; }
.soi-credits span { display: block; margin-top: 8px; }
.vc-top { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin: 4px 0 0; }
.vc-top h1.vc-hello, h1.vc-title { font-family: var(--font) !important; }
.vc-top h1.vc-hello { font-size: 1.45rem !important; font-weight: 650; letter-spacing: -0.02em !important; line-height: 1.2 !important; margin: 0; padding: 0 !important; }
.vc-sub { color: var(--ink-2); font-size: 0.98rem; margin-top: 2px; }
.vc-avatar { width: 46px; height: 46px; border-radius: 15px; display: grid; place-items: center; flex: none;
  background: var(--surface); border: 1px solid var(--hair); font-weight: 650; font-size: 1.1rem; color: var(--navy);
  box-shadow: 0 1px 2px rgb(20 22 60 / 0.06); }
h1.vc-title { font-size: 1.6rem !important; padding: 0 !important; font-weight: 650; letter-spacing: -0.025em; margin: 6px 0 0; line-height: 1.15; }

/* Hero score card */
.vc-hero { position: relative; overflow: hidden; border-radius: var(--r-card); color: white;
  background: %(pattern)s,
    radial-gradient(in oklch 90%% 70%% at 100%% 0%%, oklch(62%% 0.15 150 / 0.32), transparent 70%%),
    radial-gradient(in oklch 80%% 60%% at 0%% 100%%, oklch(64%% 0.17 40 / 0.30), transparent 70%%),
    var(--navy);
  padding: var(--pad-card) var(--pad-card) calc(var(--pad-card) + 18px);
  box-shadow: 0 2px 4px oklch(29%% 0.085 282 / 0.15), 0 24px 48px -22px oklch(29%% 0.085 282 / 0.65); }
.vc-hero-top { display: flex; justify-content: space-between; align-items: center; gap: 10px; }
.vc-hero-label { font-size: 0.95rem; font-weight: 500; color: rgb(255 255 255 / 0.78); }
.vc-band { display: inline-flex; align-items: center; gap: 6px; border-radius: var(--r-pill); padding: 5px 12px;
  background: var(--gold); color: var(--navy); font-weight: 650; font-size: 0.85rem; white-space: nowrap; }
.vc-score { font-size: 4.6rem; line-height: 1; font-weight: 700; letter-spacing: -0.04em; margin: 14px 0 4px;
  color: white; font-variant-numeric: tabular-nums; }
.vc-score .vc-count { counter-reset: vc var(--vc-n); animation: vc-count 1100ms var(--ease) both; }
.vc-score .vc-count::after { content: counter(vc); }
@keyframes vc-count { from { --vc-n: var(--from); } to { --vc-n: var(--to); } }
.vc-score small { font-size: 1.05rem; font-weight: 500; letter-spacing: 0; color: rgb(255 255 255 / 0.62); margin-left: 6px; }
.vc-delta { display: inline-flex; align-items: center; gap: 4px; font-size: 0.95rem; font-weight: 650; color: var(--gold);
  animation: vc-rise 700ms var(--ease) both; }
@keyframes vc-rise { from { opacity: 0; transform: translateY(6px); filter: blur(3px); } to { opacity: 1; transform: none; filter: none; } }
.vc-gauge { position: relative; height: 10px; border-radius: 5px; background: rgb(255 255 255 / 0.14); margin: 18px 0 8px; }
.vc-gauge i { position: absolute; inset: 0 auto 0 0; border-radius: 5px; background: var(--gold);
  width: var(--w); animation: vc-grow 1100ms var(--ease) both; }
@keyframes vc-grow { from { width: var(--w0); } to { width: var(--w); } }
.vc-gauge b { position: absolute; top: -3px; bottom: -3px; width: 2px; background: rgb(255 255 255 / 0.35); }
.vc-gauge-labels { position: relative; height: 16px; font-size: 0.75rem; color: rgb(255 255 255 / 0.62); font-weight: 500; }
.vc-gauge-labels span { position: absolute; transform: translateX(-50%%); }
.vc-gauge-labels span:first-child { transform: none; }
.vc-gauge-labels span:last-child { transform: translateX(-100%%); }
.vc-hero-foot { margin-top: 14px; font-size: 0.92rem; color: rgb(255 255 255 / 0.8); }

.vc-flag { position: absolute; left: 0; right: 0; bottom: 0; height: 18px;
  background: linear-gradient(to bottom, var(--red) 0 16.66%%, white 16.66%% 33.33%%, var(--navy-2) 33.33%% 66.66%%,
  white 66.66%% 83.33%%, var(--red) 83.33%% 100%%); }
.vc-empty-score { font-size: 1.7rem; font-weight: 650; letter-spacing: -0.02em; margin: 16px 0 6px; line-height: 1.2; }
.vc-steps { display: flex; gap: 6px; margin-top: 14px; }
.vc-steps i { flex: 1; height: 8px; border-radius: 4px; background: rgb(255 255 255 / 0.16); }
.vc-steps i.on { background: var(--gold); }


/* Score ring: open 270° arc from bottom-left (300) to bottom-right (850) */
.vc-ring { --d: 232px; --t: 16px; position: relative; width: var(--d); height: var(--d); flex: none;
  --vc-fill: var(--fill); animation: vc-fill 1100ms var(--ease) both; }
.vc-ring-sm { --d: 52px; --t: 6px; }
@keyframes vc-fill { from { --vc-fill: var(--fill0); } to { --vc-fill: var(--fill); } }
.vc-ring-track, .vc-ring-fill { position: absolute; inset: 0; border-radius: 50%%;
  -webkit-mask: radial-gradient(farthest-side, transparent calc(100%% - var(--t)), #000 calc(100%% - var(--t) + 1px));
  mask: radial-gradient(farthest-side, transparent calc(100%% - var(--t)), #000 calc(100%% - var(--t) + 1px)); }
.vc-ring-track { background: conic-gradient(from 225deg, rgb(255 255 255 / 0.13) 0 270deg, transparent 0); }
.vc-ring-fill {
  background: conic-gradient(in oklch from 225deg, var(--ring-red) 0deg, var(--ring-orange) 105deg,
    var(--ring-yellow) 160deg, var(--ring-green) 225deg, var(--ring-green) 270deg, transparent 270deg);
  -webkit-mask: radial-gradient(farthest-side, transparent calc(100%% - var(--t)), #000 calc(100%% - var(--t) + 1px)),
    conic-gradient(from 225deg, #000 var(--vc-fill), transparent 0);
  -webkit-mask-composite: source-in;
  mask: radial-gradient(farthest-side, transparent calc(100%% - var(--t)), #000 calc(100%% - var(--t) + 1px)),
    conic-gradient(from 225deg, #000 var(--vc-fill), transparent 0);
  mask-composite: intersect; }
/* Round start cap and a white knob riding the end of the fill */
.vc-ring-cap, .vc-ring-knob { position: absolute; left: 50%%; top: 50%%; width: var(--t); height: var(--t);
  margin: calc(var(--t) / -2) 0 0 calc(var(--t) / -2); border-radius: 50%%;
  transform: rotate(var(--a)) translateY(calc(var(--d) / -2 + var(--t) / 2)); }
.vc-ring-cap { --a: 225deg; background: var(--ring-red); }
.vc-ring-knob { --a: calc(225deg + var(--vc-fill)); background: white; box-shadow: 0 0 0 3px oklch(29%% 0.085 282 / 0.55), 0 2px 8px rgb(0 0 0 / 0.35); }
.vc-ring-sm .vc-ring-knob { box-shadow: 0 0 0 2px oklch(29%% 0.085 282 / 0.7); }
/* Checkpoint lines at 550 / 650 / 750, just inside the ring */
.vc-tick { position: absolute; left: 50%%; top: 50%%; width: 2px; height: 9px; margin: -4.5px 0 0 -1px; border-radius: 1px;
  background: rgb(255 255 255 / 0.55); transform: rotate(var(--a)) translateY(calc(var(--d) / -2 + var(--t) + 9px)); }
.vc-ring-sm .vc-tick { height: 4px; width: 1.5px; margin-top: -2px;
  transform: rotate(var(--a)) translateY(calc(var(--d) / -2 + var(--t) + 4px)); }
.vc-ring-center { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.vc-ring-label { font-size: 0.85rem; font-weight: 500; color: rgb(255 255 255 / 0.7); }
.vc-ring-num { font-size: 4.2rem; font-weight: 700; line-height: 1; letter-spacing: -0.04em; color: white;
  font-variant-numeric: tabular-nums; margin: 2px 0; }
.vc-ring-num .vc-count, .vc-compact-text .vc-count { counter-reset: vc var(--vc-n); animation: vc-count 1100ms var(--ease) both; }
.vc-ring-num .vc-count::after, .vc-compact-text .vc-count::after { content: counter(vc); }
.vc-ring-of { font-size: 0.85rem; color: rgb(255 255 255 / 0.62); }
.vc-ring-letter { font-size: 1rem; font-weight: 700; color: white; }
.vc-hero-ring { position: relative; display: flex; justify-content: center; margin: 10px 0 4px; }
.vc-ring-band { position: absolute; bottom: 6px; left: 50%%; transform: translateX(-50%%); }
.vc-hero-top .vc-delta { margin-left: auto; }

/* Compact tile: ring left, "Your credit score is ___" */
.vc-compact { display: flex; align-items: center; gap: 14px; color: white; background: var(--navy);
  border-radius: 20px; padding: 10px 16px 10px 10px; box-shadow: 0 12px 28px -16px oklch(29%% 0.085 282 / 0.8); }
.vc-compact-text { display: flex; flex-direction: column; line-height: 1.15; min-width: 0; }
.vc-compact-text > span:first-child { font-size: 0.85rem; color: rgb(255 255 255 / 0.72); font-weight: 500; }
.vc-compact-text b { font-size: 1.75rem; font-weight: 700; letter-spacing: -0.03em; font-variant-numeric: tabular-nums; }
.vc-compact-text b.vc-compact-wait { font-size: 1.05rem; letter-spacing: 0; margin-top: 2px; }
.vc-compact-right { margin-left: auto; display: flex; align-items: center; gap: 10px; }

/* Home: compact tile slides in as the big tile scrolls away (scroll-driven, no JS) */
[data-testid="stLayoutWrapper"]:has(> .st-key-compact-home) { position: sticky; top: 0; z-index: 60; height: 0;
  margin-bottom: -16px; }
.st-key-compact-home { padding: 10px 0 8px; opacity: 0; pointer-events: none;
  background: linear-gradient(var(--canvas) 80%%, transparent); }
@supports (animation-timeline: scroll()) {
  /* Ranges measured on the 412px layout (tile 125–491px): big tile gone by 400px, compact tile in by 430px */
  .vc-hero { animation: vc-shrink linear both; animation-timeline: scroll(nearest block);
    animation-range: 90px 400px; transform-origin: 50%% 100%%; }
  .st-key-compact-home { animation: vc-reveal linear both; animation-timeline: scroll(nearest block);
    animation-range: 350px 430px; }
}
@keyframes vc-reveal { from { opacity: 0; transform: translateY(-14px) scale(0.96); pointer-events: none; }
  to { opacity: 1; transform: none; pointer-events: auto; } }
@keyframes vc-shrink { to { transform: scale(0.86); opacity: 0; } }

/* Mini score bar (Evidence tab), pinned while scrolling */
[data-testid="stLayoutWrapper"]:has(> .st-key-mini) { position: sticky; top: 0; z-index: 50; padding-top: 10px;
  margin-top: -10px; background: linear-gradient(var(--canvas) 85%%, transparent); }
.vc-mini { display: flex; justify-content: space-between; align-items: center; gap: 12px; color: white;
  background: var(--navy); border-radius: 20px; padding: 12px 16px; box-shadow: 0 12px 28px -16px oklch(29%% 0.085 282 / 0.8); }
.vc-mini-label { font-size: 0.8rem; color: rgb(255 255 255 / 0.72); font-weight: 500; }
.vc-mini-num { font-size: 1.9rem; font-weight: 700; letter-spacing: -0.03em; line-height: 1.05; font-variant-numeric: tabular-nums; }
.vc-mini-num .vc-count { counter-reset: vc var(--vc-n); animation: vc-count 1100ms var(--ease) both; }
.vc-mini-num .vc-count::after { content: counter(vc); }
.vc-mini-wait { font-size: 1rem; font-weight: 600; margin-top: 2px; }
.vc-mini-right { display: flex; align-items: center; gap: 10px; }
.vc-sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }

/* Cards and lists */
.vc-card { background: var(--surface); border-radius: var(--r-card); padding: var(--pad-card);
  border: 1px solid rgb(255 255 255 / 0.9); box-shadow: var(--lift); }
.vc-card-head { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin-bottom: 6px; }
.vc-card h2, .vc-section h2, [class*="st-key-panel-"] h2 { font-size: 1.2rem; font-weight: 650; letter-spacing: -0.015em; margin: 0; padding: 0; line-height: 1.25; }
.vc-section { display: flex; justify-content: space-between; align-items: baseline; margin: 12px 2px 0; }
.vc-section h2 { line-height: 1.35; }
.vc-list { list-style: none; margin: 0; padding: 0; }
.vc-list li { display: flex; align-items: flex-start; gap: 14px; padding: 12px 0; margin: 0; border-top: 1px solid var(--hair); }
.vc-list li:first-child { border-top: 0; }
.vc-li-main { flex: 1; min-width: 0; }
.vc-li-title .vc-th { display: block; margin-top: 1px; }
.vc-th-h { display: block; font-size: 0.85rem; font-weight: 400; letter-spacing: 0; margin-top: 2px; color: var(--ink-3); }
.vc-stack { flex-direction: column; align-items: flex-start !important; gap: 0 !important; }
.vc-card-head h2, .vc-section h2 { padding-bottom: 0 !important; margin-bottom: 0 !important; }
[class*="st-key-panel-"] h2 { font-size: 1.2rem !important; font-weight: 650 !important; letter-spacing: -0.015em; line-height: 1.25 !important; padding: 0 !important; }
.st-key-panel-send div[data-baseweb="select"] > div { min-height: 52px; border-radius: 14px; background: var(--surface);
  border: 1px solid var(--hair-strong) !important; font-size: 1rem; box-shadow: var(--lift-sm); background-color: var(--surface) !important; }
.st-key-panel-send div[data-baseweb="select"] > div:focus-within { border-color: var(--navy); }
.vc-card-head.vc-stack { margin-bottom: 2px; }
.vc-section.vc-stack { margin: 12px 2px 0; }
.vc-pts { align-self: center; }
.vc-tile-sym { width: 56px; height: 56px; border-radius: var(--r-tile); display: grid; place-items: center; flex: none;
  background: var(--sunken); color: var(--navy); font-family: 'Material Symbols Rounded'; font-size: 26px; }
.vc-sample { display: inline-flex; padding: 1px 8px; border-radius: 999px; background: var(--off-soft); color: var(--off);
  font-size: 0.78rem; font-weight: 600; vertical-align: 1px; white-space: nowrap; }
.vc-report-score { display: flex; align-items: baseline; gap: 8px; margin: 14px 0 6px; font-size: 3rem; font-weight: 700;
  letter-spacing: -0.035em; color: var(--navy); line-height: 1; }
.vc-report-score small { font-size: 1rem; font-weight: 500; letter-spacing: 0; color: var(--ink-3); }
.vc-report-score .vc-band { margin-left: auto; align-self: center; letter-spacing: 0; }
.vc-report-score.empty { font-size: 1.4rem; letter-spacing: -0.015em; }

.vc-li-title { font-weight: 600; font-size: 1.02rem; line-height: 1.3; }
.vc-li-sub { color: var(--ink-2); font-size: 0.88rem; line-height: 1.35; margin-top: 2px; }
.vc-pts { font-weight: 650; font-size: 1.02rem; color: var(--ok); white-space: nowrap; font-variant-numeric: tabular-nums; }
.vc-pts.zero { color: var(--ink-3); }
.vc-chip { display: inline-flex; align-items: center; gap: 5px; border-radius: var(--r-pill); padding: 3px 10px 3px 8px;
  font-size: 0.8rem; font-weight: 600; white-space: nowrap; margin-top: 6px; }
.vc-chip.verified { color: var(--ok); background: var(--ok-soft); }
.vc-chip.checking { color: var(--wait); background: var(--wait-soft); }
.vc-chip.rejected { color: var(--off); background: var(--off-soft); }
.vc-note { display: flex; gap: 10px; align-items: flex-start; color: var(--ink-2); font-size: 0.9rem; line-height: 1.45; }
.vc-note .vc-icon { margin-top: 2px; color: var(--ink-3); }
/* Profile: the report card as an object */
.vc-report-card { position: relative; overflow: hidden; border-radius: var(--r-card); color: white;
  background: %(pattern)s,
    radial-gradient(in oklch 90%% 70%% at 100%% 0%%, oklch(62%% 0.15 150 / 0.28), transparent 70%%),
    radial-gradient(in oklch 80%% 60%% at 0%% 100%%, oklch(64%% 0.17 40 / 0.24), transparent 70%%), var(--navy);
  padding: 18px var(--pad-card) calc(18px + 18px);
  box-shadow: 0 2px 4px oklch(29%% 0.085 282 / 0.15), 0 24px 48px -22px oklch(29%% 0.085 282 / 0.65); }
.vc-rc-top { display: flex; justify-content: space-between; align-items: center; font-size: 0.85rem; font-weight: 500;
  color: rgb(255 255 255 / 0.75); }
.vc-sample.on-navy { background: rgb(255 255 255 / 0.14); color: rgb(255 255 255 / 0.85); }
.vc-evidence-summary > strong { display: block; margin: 3px 0 14px; font-size: clamp(1.8rem, 9vw, 2.7rem);
  line-height: 1.15; letter-spacing: -0.035em; overflow-wrap: anywhere; font-variant-numeric: tabular-nums; }
.vc-evidence-metrics { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); margin: 0;
  border-top: 1px solid rgb(255 255 255 / 0.2); padding-top: 11px; gap: 10px; }
.vc-evidence-metrics dt { font-size: 0.8rem; line-height: 1.25; color: rgb(255 255 255 / 0.8); }
.vc-evidence-metrics > div { display: flex; flex-direction: column; justify-content: space-between; }
.vc-evidence-metrics dd { font-size: 1.15rem; font-weight: 650; margin: 2px 0 0; }
.vc-evidence-examples { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%%, 130px), 1fr)); gap: 12px; }
.vc-evidence-examples article { min-width: 0; border-top: 1px solid var(--hair); padding-top: 10px; overflow-wrap: anywhere; }
.vc-evidence-examples .vc-chip { white-space: normal; margin: 0; }
.vc-evidence-examples strong, .vc-evidence-examples b, .vc-evidence-examples time, .vc-evidence-examples small { display: block; }
.vc-evidence-examples strong { color: var(--navy); font-size: 1.5rem; line-height: 1.25; margin: 8px 0 2px; }
.vc-evidence-examples b { font-size: 0.95rem; }
.vc-evidence-examples time, .vc-evidence-examples small { color: var(--ink-2); font-size: 0.8rem; }
.vc-evidence-examples p { font-size: 0.9rem; line-height: 1.4; margin: 7px 0; }
.vc-evidence-source { margin-top: 8px; padding-top: 9px; border-top: 1px solid var(--hair);
  color: var(--ink-2); font-size: 0.8rem; overflow-wrap: anywhere; }
.vc-rc-main { display: flex; align-items: center; gap: 18px; margin: 14px 0 16px; }
.vc-rc-who { display: flex; flex-direction: column; align-items: flex-start; gap: 4px; min-width: 0; }
.vc-rc-who b { font-size: 1.5rem; font-weight: 700; letter-spacing: -0.02em; line-height: 1.15; }
.vc-rc-who span:not(.vc-band) { font-size: 0.9rem; color: rgb(255 255 255 / 0.72); }
.vc-rc-who .vc-band { margin-top: 6px; }
.vc-band.muted { background: rgb(255 255 255 / 0.14); color: white; }
.vc-rc-meta { display: grid; grid-template-columns: max-content minmax(0, 1fr) minmax(0, 1fr); margin: 0;
  border-top: 1px solid rgb(255 255 255 / 0.14); padding-top: 12px; }
.vc-rc-meta > div + div { border-left: 1px solid rgb(255 255 255 / 0.14); padding-left: 12px; }
.vc-rc-meta dt { font-size: 0.75rem; color: rgb(255 255 255 / 0.62); font-weight: 500; }
.vc-rc-meta dd { margin: 2px 0 0; font-size: 1.05rem; font-weight: 650; white-space: nowrap; }
.vc-rc-meta > div:first-child { padding-right: 12px; }
@media (max-width: 380px) { .vc-rc-meta dd { font-size: 0.95rem; } }
.st-key-persona_pick, .st-key-persona_pick [data-testid="stButtonGroup"] { width: 100%% !important; }
.st-key-persona_pick [role="radiogroup"] { flex-wrap: nowrap !important; width: 100%% !important; max-width: none !important; }
.st-key-persona_pick button { flex: 1 1 auto; padding: 0 12px; }
.st-key-tabbar button[aria-checked="true"] p { color: var(--navy) !important; }
.vc-list-sm .vc-tile-sym { width: 44px; height: 44px; font-size: 22px; border-radius: var(--r-tile); }
.vc-ring-md { --d: 112px; --t: 10px; }
.vc-ring-md .vc-tick { display: none; }
.vc-ring-num.md { font-size: 2rem; letter-spacing: -0.035em; }
.vc-ring-md .vc-ring-of { font-size: 0.72rem; margin-top: -2px; }
.vc-report-empty { width: 112px; height: 112px; flex: none; border-radius: 50%%; border: 10px solid rgb(255 255 255 / 0.13);
  display: flex; flex-direction: column; align-items: center; justify-content: center; }
.vc-report-empty span { font-size: 2rem; font-weight: 700; line-height: 1; }
.vc-report-empty small { font-size: 0.75rem; color: rgb(255 255 255 / 0.65); }
.vc-tile-sym.sm { width: 44px; height: 44px; font-size: 22px; border-radius: var(--r-tile); }
.vc-list-center li { align-items: center; }
.vc-note-flat { padding: 0 4px; margin-top: -4px; }
.vc-note b { color: var(--ink); font-weight: 600; }
.vc-statement .vc-st-period { margin: 10px 0 12px; font-size: 1.05rem; font-weight: 600; }
.vc-st-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0; margin: 0; }
.vc-st-grid > div { padding: 10px 0; border-top: 1px solid rgb(255 255 255 / 0.14); }
.vc-st-grid > div:nth-child(even) { padding-left: 14px; border-left: 1px solid rgb(255 255 255 / 0.14); }
.vc-st-grid dt { font-size: 0.75rem; color: rgb(255 255 255 / 0.62); font-weight: 500; }
.vc-st-grid dd { margin: 2px 0 0; font-size: 1.15rem; font-weight: 650; white-space: nowrap; }
.vc-st-right { display: flex; flex-direction: column; align-items: flex-end; gap: 0; flex: none; }
.vc-st-right .vc-chip { margin-top: 4px; }
.vc-st-amt { font-weight: 650; font-size: 1rem; }
.vc-st-more { margin-top: 10px; padding-top: 12px; border-top: 1px solid var(--hair); font-size: 0.88rem; font-weight: 600; color: var(--ink-2); }
.vc-sent-head { font-size: 0.85rem; font-weight: 600; color: var(--ink-2); padding-top: 12px; border-top: 1px solid var(--hair); }
[class*="st-key-panel-"] { gap: 12px !important; background: var(--surface); border-radius: var(--r-card); padding: var(--pad-card);
  border: 1px solid rgb(255 255 255 / 0.9); box-shadow: var(--lift); }
.vc-field-error { font-size: 0.88rem; font-weight: 600; color: var(--red); }
[class*="st-key-panel-"] [data-testid="stTextInput"] input { min-height: 48px; font-size: 1.05rem; border-radius: 12px; }
[class*="st-key-panel-"] [data-testid="stTextInput"] > div > div { border-radius: 14px; background: var(--surface) !important;
  border: 1px solid var(--hair-strong) !important; }
[class*="st-key-panel-"] [data-testid="stCheckbox"] p, [class*="st-key-panel-"] [data-testid="stToggle"] p { font-size: 1rem; font-weight: 600; color: var(--ink); }
[class*="st-key-panel-"] .stButton > button[kind="secondary"] { min-height: 48px; }
[class*="st-key-panel-banks"] [data-testid="stHorizontalBlock"] { padding: 6px 0; border-top: 1px solid var(--hair); }
[class*="st-key-danger-"] .stButton > button { color: var(--red); border-color: oklch(50%% 0.19 20 / 0.35); background: var(--surface); }
[class*="st-key-danger-"] .stButton > button:hover { background: var(--red-soft); color: var(--red); border-color: var(--red); }
.st-key-del-yes .stButton > button { background: var(--red) !important; color: white !important; border-color: transparent !important; }
.vc-signed-out { text-align: center; padding: 18vh 8px 8px; display: flex; flex-direction: column; align-items: center; gap: 6px; }
.vc-so-mark { width: 72px; height: 72px; border-radius: 24px; display: grid; place-items: center; color: white;
  background: var(--navy); box-shadow: 0 14px 30px -14px oklch(29%% 0.085 282 / 0.7); margin-bottom: 10px; }
.vc-card-tight { padding-top: 10px; padding-bottom: 10px; }
.vc-checks { list-style: none; margin: 8px 0 0; padding: 0; display: grid; gap: 4px; }
.vc-checks li { display: flex; gap: 8px; align-items: flex-start; font-size: 0.86rem; line-height: 1.35; color: var(--ink-2); margin: 0; }
.vc-checks li .vc-icon { margin-top: 1px; flex: none; }
.vc-checks li.ok .vc-icon { color: var(--ok); }
.vc-checks li.bad { color: var(--ink); }
.vc-checks li.bad .vc-icon { color: var(--red); }
.vc-checks b { font-weight: 600; color: inherit; }
.vc-result { border-radius: 16px; padding: 12px 14px; }
.vc-result.ok { background: var(--ok-soft); }
.vc-result.bad { background: var(--red-soft); }
.vc-result-head { font-weight: 650; font-size: 0.98rem; }
.vc-consent { background: var(--sunken); border-radius: 14px; padding: 12px 14px; font-size: 0.9rem; line-height: 1.45; color: var(--ink-2); }
.vc-consent b { color: var(--ink); }
.vc-consent ul { margin: 6px 0 6px 18px; padding: 0; }
[class*="st-key-panel-"] [data-testid="stFileUploaderDropzone"] { border-radius: 16px; border: 1.5px dashed var(--hair-strong);
  background: var(--canvas); padding: 16px; }
[class*="st-key-panel-"] [data-testid="stFileUploaderDropzone"] button { border-radius: 999px; }
[class*="st-key-panel-"] [data-testid="stFileUploader"] label p { font-weight: 600; color: var(--ink-2); font-size: 0.88rem; }
.st-key-link_pick [role="radiogroup"] { flex-wrap: wrap !important; }
.vc-flow-head { display: flex; gap: 12px; align-items: center; }
[class*="st-key-flow-"] { gap: 8px !important; padding: 12px; border-radius: 16px; background: var(--canvas); border: 1px solid var(--hair); }
[class*="st-key-flow-"] [data-testid="stFileUploaderDropzone"] { background: var(--surface) !important; padding: 10px 12px !important; }
.vc-result-head .vc-icon { color: var(--ok); vertical-align: -3px; }
.vc-report dl { display: grid; grid-template-columns: auto 1fr; gap: 10px 16px; margin: 12px 0 0; font-size: 0.98rem; }
.vc-report dt { color: var(--ink-2); }
.vc-report dd { margin: 0; font-weight: 600; text-align: right; }

/* Buttons: pills */
.stButton > button, .stDownloadButton > button {
  font-family: var(--font); min-height: 56px; border-radius: var(--r-pill); font-weight: 600; font-size: 1.05rem;
  border: 1px solid var(--hair-strong); background: var(--surface); color: var(--ink); box-shadow: none;
  transition: background-color 160ms ease-out, transform 140ms var(--ease), border-color 160ms ease-out; }
.stButton > button p, .stDownloadButton > button p { font-size: 1.05rem; font-weight: 600; }
.stButton > button:hover, .stDownloadButton > button:hover { border-color: var(--navy); color: var(--navy); }
.stButton > button:active, .stDownloadButton > button:active { transform: scale(0.98); }
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
  background: var(--navy); color: white; border-color: transparent; }
.stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover { background: var(--navy-2); color: white; }

/* Disabled pills read as unavailable, not as a live primary action */
.stButton > button:disabled, .stDownloadButton > button:disabled,
.stButton > button[kind="primary"]:disabled, .stDownloadButton > button[kind="primary"]:disabled {
  background: var(--sunken) !important; color: var(--ink-3) !important; border-color: transparent !important;
  box-shadow: none !important; cursor: not-allowed; opacity: 1; }

/* Evidence rows: buttons that look like list rows. Rows in a group sit 10px apart (gap 16 − 6) */
[data-testid="stLayoutWrapper"]:has(> [class*="st-key-row-"]) + [data-testid="stLayoutWrapper"]:has(> [class*="st-key-row-"]),
[class*="st-key-row-"] + [class*="st-key-row-"] { margin-top: -6px; }
[class*="st-key-row-"] .stButton > button { border-radius: var(--r-row); min-height: 76px; justify-content: flex-start;
  text-align: left; padding: var(--pad-row) 48px var(--pad-row) var(--pad-row); border: 1px solid rgb(255 255 255 / 0.9);
  background: var(--surface); position: relative; box-shadow: var(--lift-sm); }
[class*="st-key-row-"] .stButton > button > div, [class*="st-key-row-"] .stButton > button > div > span {
  justify-content: flex-start; align-items: center; gap: 14px; width: 100%%; }
[class*="st-key-row-"] .stButton > button > div > span > span:first-child { width: auto !important; height: auto !important; margin: 0 !important; }
[class*="st-key-row-"] .stButton > button [data-testid="stIconMaterial"] {
  width: 56px; height: 56px; border-radius: var(--r-tile); background: var(--sunken); color: var(--navy);
  display: grid; place-items: center; font-size: 26px; flex: none; }
[class*="st-key-row-"] .stButton > button [data-testid="stMarkdownContainer"] { text-align: left; }
[class*="st-key-row-"] .stButton > button p { margin: 0; font-size: 1.02rem; font-weight: 600; line-height: 1.3; text-align: left; }
[class*="st-key-row-"] .stButton > button p span { display: inline-block; font-size: 0.86rem; font-weight: 400; line-height: 1.35;
  color: var(--ink-2) !important; margin-top: 2px; }
[class*="st-key-row-"] .stButton > button::after { content: ""; position: absolute; right: 20px; top: 50%%; width: 9px; height: 9px;
  border-right: 2px solid var(--ink-3); border-top: 2px solid var(--ink-3); transform: translateY(-50%%) rotate(45deg); }
[class*="st-key-row-"] .stButton > button:disabled { opacity: 1; background: var(--sunken) !important; border-color: transparent !important; color: var(--ink-2) !important; cursor: default; box-shadow: none !important; }
[class*="st-key-row-"] .stButton > button:disabled [data-testid="stIconMaterial"] { background: var(--surface); }
[class*="st-key-row-"] .stButton > button:disabled::after { width: 16px; height: 8px; right: 18px; border: 0;
  border-left: 2.5px solid var(--ok); border-bottom: 2.5px solid var(--ok); transform: translateY(-70%%) rotate(-45deg); }
/* Added but not counted / still checking: no green tick */
[class*="-rejected-"] .stButton > button:disabled::after, [class*="-checking-"] .stButton > button:disabled::after { display: none; }
[class*="st-key-row-"] .stButton > button:hover:not(:disabled) { border-color: var(--hair-strong); color: var(--ink); background: var(--surface); }

/* Segmented controls (persona) */
[data-testid="stButtonGroup"] { width: 100%%; }
[data-testid="stButtonGroup"] [role="radiogroup"] { gap: 8px; flex-wrap: wrap; }
[data-testid="stButtonGroup"] button { border-radius: var(--r-pill) !important; min-height: 44px; padding: 0 16px;
  border: 1px solid var(--hair-strong) !important; background: var(--surface) !important; color: var(--ink-2) !important; }
[data-testid="stButtonGroup"] button[aria-checked="true"] {
  background: var(--navy) !important; color: white !important; border-color: transparent !important; }
[data-testid="stButtonGroup"] button p { font-weight: 600; }

/* Bottom tab bar: floating Liquid Glass capsule (functional layer only).
   One glass lens slides behind the selected tab; on scroll-down the capsule collapses to a circle. */
.st-key-tabbar { position: fixed !important; left: 50%%; transform: translateX(-50%%); z-index: 1000;
  bottom: calc(12px + env(safe-area-inset-bottom)); width: min(440px, calc(100vw - 20px)) !important;
  padding: 6px; border-radius: 999px; overflow: hidden;
  background: linear-gradient(180deg, rgb(255 255 255 / 0.30), rgb(255 255 255 / 0.12));
  -webkit-backdrop-filter: blur(12px) saturate(1.9) brightness(1.04); backdrop-filter: blur(12px) saturate(1.9) brightness(1.04);
  border: 1px solid rgb(255 255 255 / 0.55);
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 0.95), inset 0 -1px 1px rgb(255 255 255 / 0.45),
    inset 0 0 0 1px rgb(255 255 255 / 0.18), 0 2px 6px rgb(70 50 20 / 0.10), 0 18px 40px -16px rgb(70 50 20 / 0.38);
  transition: width 420ms var(--spring), padding 300ms var(--ease); }
.st-key-tabbar .st-key-tab, .st-key-tabbar [data-testid="stButtonGroup"] { width: 100%% !important; margin: 0; }
.st-key-tabbar [role="radiogroup"] { position: relative; display: flex !important; flex-wrap: nowrap !important;
  gap: 4px !important; width: 100%% !important; max-width: none !important; --i: 0; }
.st-key-tabbar:has(button:nth-of-type(2)[aria-checked="true"]) [role="radiogroup"] { --i: 1; }
.st-key-tabbar:has(button:nth-of-type(3)[aria-checked="true"]) [role="radiogroup"] { --i: 2; }
.st-key-tabbar:has(button:nth-of-type(4)[aria-checked="true"]) [role="radiogroup"] { --i: 3; }
.st-key-tabbar:has(button:nth-of-type(5)[aria-checked="true"]) [role="radiogroup"] { --i: 4; }
/* The sliding oval: a brighter glass lens with a specular rim */
.st-key-tabbar [role="radiogroup"]::before { content: ""; position: absolute; top: 0; bottom: 0; left: 0; z-index: 0;
  width: calc((100%% - 16px) / 5); border-radius: 999px;
  transform: translateX(calc(var(--i) * (100%% + 4px)));
  background: linear-gradient(180deg, rgb(255 255 255 / 0.92), rgb(255 255 255 / 0.62));
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 1), inset 0 -1px 0 rgb(70 50 20 / 0.06),
    0 1px 2px rgb(70 50 20 / 0.10), 0 6px 16px -6px rgb(70 50 20 / 0.30);
  transition: transform 460ms var(--spring), width 420ms var(--spring); }
.st-key-tabbar button { position: relative; z-index: 1; flex: 1 1 0 !important; min-width: 0 !important; max-width: none !important;
  min-height: 56px !important; border: 0 !important; padding: 4px 0 !important; background: transparent !important;
  color: var(--ink-2) !important; border-radius: 999px !important; box-shadow: none !important; overflow: hidden;
  transition: flex-grow 420ms var(--spring), opacity 200ms ease-out, color 160ms ease-out, transform 140ms var(--ease) !important; }
.st-key-tabbar button > div > span { display: flex !important; flex-direction: column !important; align-items: center; gap: 1px !important; }
.st-key-tabbar button > div { justify-content: center; }
.st-key-tabbar button [data-testid="stIconMaterial"] { font-size: 25px; transition: color 160ms ease-out; }
.st-key-tabbar button p { font-size: 0.72rem !important; font-weight: 600; white-space: nowrap;
  transition: opacity 180ms ease-out, max-height 300ms var(--ease); max-height: 20px; }
.st-key-tabbar button:active { transform: scale(0.94); }
.st-key-tabbar button[aria-checked="true"] { color: var(--navy) !important; background: transparent !important; }
.st-key-tabbar button[aria-checked="true"] [data-testid="stIconMaterial"] { color: var(--red); }
/* Collapsed: a 68px glass circle showing only the current tab's icon */
.st-key-tabbar.vc-collapsed { width: 68px !important; cursor: pointer; }
.st-key-tabbar.vc-collapsed button:not([aria-checked="true"]) { flex-grow: 0 !important; opacity: 0; pointer-events: none; }
.st-key-tabbar.vc-collapsed button p { opacity: 0; max-height: 0; }
.st-key-tabbar.vc-collapsed [role="radiogroup"] { gap: 0 !important; }
.st-key-tabbar.vc-collapsed [role="radiogroup"]::before { width: 100%%; transform: none; }
.st-key-navjs { display: none !important; }
/* Hard-centre the bar's contents on every device: fixed heights, no inherited margins or labels */
.st-key-tabbar { display: flex !important; align-items: center !important; justify-content: center !important;
  height: 68px !important; box-sizing: border-box !important; }
.st-key-tabbar > *, .st-key-tabbar [data-testid="stElementContainer"], .st-key-tabbar .st-key-tab,
.st-key-tabbar [data-testid="stButtonGroup"] { margin: 0 !important; padding: 0 !important; width: 100%% !important;
  height: 56px !important; min-height: 0 !important; display: flex !important; align-items: center !important; }
.st-key-tabbar [data-testid="stWidgetLabel"] { display: none !important; }
.st-key-tabbar [role="radiogroup"] { height: 56px !important; align-items: stretch !important; margin: 0 !important; }
.st-key-tabbar button { height: 56px !important; min-height: 56px !important; margin: 0 !important; line-height: 1 !important; }
.st-key-tabbar button > div, .st-key-tabbar button > div > span { height: 100%%; justify-content: center !important; align-items: center !important; }
.st-key-tabbar button p { margin: 0 !important; line-height: 1.1 !important; }

/* Accessibility: solid bar when transparency is reduced or contrast is raised; no springs when motion is reduced */
@media (prefers-reduced-transparency: reduce), (prefers-contrast: more) {
  .st-key-tabbar { background: var(--surface); -webkit-backdrop-filter: none; backdrop-filter: none; border-color: var(--hair-strong); }
  .st-key-tabbar [role="radiogroup"]::before { background: var(--sunken); }
}
@media (prefers-reduced-motion: reduce) {
  .st-key-tabbar, .st-key-tabbar button, .st-key-tabbar [role="radiogroup"]::before { transition: none !important; }
}

/* Toasts as an Android-style snackbar above the tab bar */
[data-testid="stToastContainer"] { top: auto !important; bottom: calc(92px + env(safe-area-inset-bottom)) !important;
  left: 50%% !important; right: auto !important; transform: translateX(-50%%) !important;
  width: min(456px, calc(100vw - 24px)) !important; max-width: none !important; margin: 0 !important; padding: 0 !important;
  align-items: stretch !important; }
[data-testid="stToast"] { box-sizing: border-box; width: 100%% !important; max-width: 100%% !important; margin: 0 !important;
  font-family: var(--font); border-radius: 16px; background: var(--ink) !important; color: white !important;
  box-shadow: 0 12px 30px -12px rgb(20 22 60 / 0.5); }
[data-testid="stToast"] * { color: white !important; }

@media (prefers-reduced-motion: reduce) {
  .vc-ring, .vc-count, .vc-delta, .vc-hero { animation: none !important; }
  .vc-count { --vc-n: var(--to); }
  .vc-ring { --vc-fill: var(--fill); }
}
</style>
"""


def inject_css() -> None:
    vars_ = "\n".join(f"  --{k}: {oklch_css(k)};" for k in TOKENS)
    st.markdown(CSS % {"vars": vars_, "pattern": _PATTERN}, unsafe_allow_html=True)
