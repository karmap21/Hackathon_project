# VendorCredit pitch deck · Design

**For:** whoever builds or edits the deck (`pitch/index.html`, `pitch/VendorCredit.pptx`). **Owner:** Adi (design), Rishabh (deck content).
**Rule:** the deck is the app on a big screen. Judges see the slides and the live phone one after another, so they must look like one product. Every token below comes from the app's [DESIGN.md](../DESIGN.md). If the two disagree, the app wins.

> **Current gap:** `pitch/index.html` uses green (`#136453`) on cream with Georgia serif. That's a different brand from the app (Thai navy, temple gold, Anuphan). Re-skin it with the tokens below before rehearsal. The story also needs updating: the script still leads with the loan offer, while the app now leads with the **credit score built from proof** (see *Slide plan*).

---

## 1. Format

- **Canvas:** 16:9, 1920 × 1080, with 96px safe margins on all sides. Content never sits closer than 96px to an edge, because projectors crop.
- **Grid:** 12 columns, 120px each with 24px gutters. Text sits in the left 7 columns, and phone captures or the score ring sit in the right 5.
- **One idea per slide.** A slide title is a question the speaker answers (keep the current pattern: "What would the cart cost each month?").
- **Projector rule:** nothing below **28px**. Body text is 32px, numbers 96–160px. If it doesn't fit at 32px, cut words.

## 2. Colour (OKLCH, as in the app)

| Token | Value | Hex (approx.) | Use on slides |
|---|---|---|---|
| `canvas` | `oklch(96.4% 0.019 84)` | `#f9f2e5` | Slide background (warm cream) |
| `surface` | `oklch(100% 0 0)` | `#ffffff` | Cards, phone-capture frames |
| `navy` | `oklch(29% 0.085 282)` | `#262354` | Title slide background, hero panels, headline text |
| `ink` | `oklch(21% 0.035 280)` | `#151628` | Body text on cream |
| `ink-2` | `oklch(46% 0.025 280)` | `#555766` | Secondary text, captions |
| `gold` | `oklch(83% 0.145 85)` | `#f2bf47` | **The score and its band only** (chip, big number highlight) |
| `red` | `oklch(50% 0.19 20)` | `#b71532` | Flag stripe and one "not counted" mark per slide, at most |
| `ok` | `oklch(51% 0.12 155)` | `#127946` | "Verified" / "On time" ticks |
| `ring-red → ring-yellow → ring-green` | see app tokens | — | Only inside the score ring |

Rules:
- **Gold is the score.** Don't use it for decoration, bullets or highlights that aren't about the number.
- **Traffic-light colours only in the ring.** A late or unpaid bill on a slide uses an icon and a word ("Unpaid"), not a red fill.
- **Gradients** are interpolated in OKLCH (`linear-gradient(in oklch, …)`) and appear only in the score ring and the navy panel's soft glows.
- **Borders** use alpha colours (`rgb(70 50 20 / 0.12)` on cream) rather than solid hex.
- Contrast: body text on cream ≥ 7:1 (`ink`), captions ≥ 4.5:1 (`ink-2`). White on navy is fine at any size.

## 3. Type

One family, **Anuphan** (Thai + Latin), self-hosted from `static/fonts/` (or install it for PowerPoint). Fallbacks: `-apple-system, "Sukhumvit Set", "Noto Sans Thai", sans-serif`. **No serif.**

| Style | Size / weight | Tracking | Use |
|---|---|---|---|
| Hero number | 160px / 700, tabular | −0.04em | The score on the score slide |
| Big number | 96px / 700, tabular | −0.035em | ฿ amounts, "+48", counts |
| Slide title | 64px / 650 | −0.02em | The slide's question, 2 lines max |
| Thai subtitle | 32px / 400, `ink-2` | 0 | Under the title, e.g. *คะแนนเครดิตจากหลักฐานจริง* |
| Body | 32px / 400, line-height 1.4 | 0 | Max 3 lines per block, 60 characters per line |
| Label | 24px / 600, `ink-2` | 0 | Small captions under numbers and phone captures (the only text allowed below 28px) |

Numbers always use tabular figures and the ฿ sign (`฿12,000`, not "12,000 baht").

## 4. Shape and depth

- **Radii:** cards 28px, inner tiles 20px, pills 999px. Nested radius = outer − padding (a 28px card with 8px padding has 20px tiles).
- **Shadows (cream):** `0 1px 2px rgb(70 50 20 / .06), 0 18px 36px -18px rgb(70 50 20 / .22)`. Navy panels use `0 24px 48px -22px oklch(29% .085 282 / .65)`.
- **Flag band:** the app's five-stripe band (red / white / navy ×2 / white / red), 18px tall, on the bottom edge of every navy panel. It's the brand signature: use it on the title slide and the score slide only.

## 5. Components (reuse from the app)

| Component | How it looks on a slide |
|---|---|
| **Score ring** | 420px open ring (270°, gap at the bottom). Red → yellow → green fill up to the score, checkpoint ticks at 550/650/750, the number inside at 160px, gold band chip in the gap. Use the real app capture or rebuild it in SVG with the same OKLCH stops |
| **Navy panel** | Navy with the faint "เครดิต CREDIT" texture and the flag band. Holds the hero number or the title |
| **Evidence row** | White pill-row with a 56px icon tile, title and grey subline, and a green ✓ or "+pts" on the right. For "what counts" lists, 3 rows max |
| **Check list** | ✓ / ✗ lines exactly like the upload result in the app: "✓ Name matches · Pim T.", "✗ Unpaid · 16 days overdue" |
| **Phone capture** | A real screenshot from the running app at 412px width, in a 36px-radius white frame with a soft shadow. **No fake device mockups** and no invented UI; capture with `?still=1` |

## 6. Imagery

- **Only real captures of the app** (demo links in [HANDOVER_UI.md](../HANDOVER_UI.md) §4, e.g. `?persona=demo01&tab=Evidence&still=1`). The six earlier PNGs are on Adi's laptop in `pitch/screens/`.
- No stock photos of "Thai street food", no emoji, no clip-art icons. Icons are Material Symbols Rounded (as in the app), stroke weight matched to the adjacent text.
- Every slide with numbers carries a small **"Sample data"** label (24px, `ink-2`, bottom-left inside the safe margin).

## 7. Motion (HTML deck)

- One transition: a 300ms cross-fade between slides. No flying or bouncing.
- On the score slide only, the ring may fill from 300 to the score (1.1s, ease-out). Turn it off with reduced motion.
- No animation on any slide with more than one number.

## 8. Slide plan (score-first story, 3:00 total)

This matches the app as built. Timings follow MASTER.md; the speakers keep their slots.

| # | Speaker | Title (question) | Visual | Live phone moment |
|---|---|---|---|---|
| 1 | Rishabh 0:00–0:30 | *Can Pim prove she's creditworthy without a credit score?* | Navy panel, flag band, one line: "Millions of Thai vendors have no credit history a bank can read." | — |
| 2 | Adi 0:30–1:15 | *What does proof look like?* | 3 evidence rows (statement, bill, PromptPay) plus the check list | **Upload live as Mali**: statement into both PromptPay slots, then a bill. The score ring appears and rises |
| 3 | Yash 1:15–1:50 | *How is the score built?* | Score ring (hero) plus 3 reason rows with points | Point at "What's building your score" on Home |
| 4 | Diya 1:50–2:20 | *What doesn't count?* | Check list: ✗ unpaid bill (Pim), ✗ wrong name, "family transfer set aside" | **Upload Pim's unpaid bill**: "it's real, but unpaid, so it earns no points yet" |
| 5 | Karma 2:20–2:50 | *How did we build it, and what's next?* | AI-use highlights (Codex plus Claude Code, from both logs) and the pilot ask | Show the PDF statement and "Send to a bank" |

Backup: if the live phone fails, each "live" row has a matching capture slide.

## 9. Don't

- Green-and-serif styling (the current `index.html` palette). It isn't our brand.
- More than one gold element per slide, or gold on text that isn't the score.
- Paragraphs. If the speaker says it, the slide doesn't need to.
- Glass or blur effects on slides. Glass is reserved for the app's menu bar.
- Claims we can't back up: no real-bank partnerships, adoption numbers or market sizes unless Rishabh has verified the source. Partner banks are "illustrative".
