---
name: VendorCredit
description: A phone-first credit score built from everyday evidence, dressed in the Thai flag and temple gold.
colors:
  canvas: "oklch(96.4% 0.019 84)"
  surface: "oklch(100% 0 0)"
  sunken: "oklch(94.3% 0.016 82)"
  ink: "oklch(21% 0.035 280)"
  ink-2: "oklch(46% 0.025 280)"
  ink-3: "oklch(55% 0.02 280)"
  navy: "oklch(29% 0.085 282)"
  navy-2: "oklch(36% 0.09 282)"
  red: "oklch(50% 0.19 20)"
  gold: "oklch(83% 0.145 85)"
  ok: "oklch(51% 0.12 155)"
  ok-soft: "oklch(95% 0.04 155)"
  wait: "oklch(52% 0.11 65)"
  wait-soft: "oklch(95.5% 0.045 80)"
  off: "oklch(50% 0.02 280)"
  off-soft: "oklch(94.5% 0.006 280)"
  hair: "rgb(70 50 20 / 0.09)"
  hair-strong: "rgb(70 50 20 / 0.15)"
typography:
  display:
    fontFamily: "Anuphan, -apple-system, BlinkMacSystemFont, Sukhumvit Set, Thonburi, Noto Sans Thai, sans-serif"
    fontSize: "4.6rem"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "-0.04em"
    fontFeature: "tnum"
  headline:
    fontFamily: "Anuphan, sans-serif"
    fontSize: "1.6rem"
    fontWeight: 650
    lineHeight: 1.15
    letterSpacing: "-0.025em"
  title:
    fontFamily: "Anuphan, sans-serif"
    fontSize: "1.2rem"
    fontWeight: 650
    lineHeight: 1.25
    letterSpacing: "-0.015em"
  body:
    fontFamily: "Anuphan, sans-serif"
    fontSize: "1.02rem"
    fontWeight: 600
    lineHeight: 1.3
  body-sub:
    fontFamily: "Anuphan, sans-serif"
    fontSize: "0.88rem"
    fontWeight: 400
    lineHeight: 1.35
  thai-sub:
    fontFamily: "Anuphan, sans-serif"
    fontSize: "0.85rem"
    fontWeight: 400
  label:
    fontFamily: "Anuphan, sans-serif"
    fontSize: "0.8rem"
    fontWeight: 600
rounded:
  card: "28px"
  row: "20px"
  toast: "16px"
  avatar: "15px"
  tile: "10px"
  pill: "999px"
spacing:
  stack: "14px"
  gutter: "18px"
  pad-row: "10px"
  pad-card: "22px"
  section-top: "22px"
components:
  button-primary:
    backgroundColor: "{colors.navy}"
    textColor: "{colors.surface}"
    rounded: "{rounded.pill}"
    height: "56px"
  button-primary-hover:
    backgroundColor: "{colors.navy-2}"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    height: "56px"
  score-card:
    backgroundColor: "{colors.navy}"
    textColor: "{colors.surface}"
    rounded: "{rounded.card}"
    padding: "22px 22px 40px"
  band-chip:
    backgroundColor: "{colors.gold}"
    textColor: "{colors.navy}"
    rounded: "{rounded.pill}"
    padding: "5px 12px"
  card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.card}"
    padding: "{spacing.pad-card}"
  evidence-row:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.row}"
    padding: "10px 48px 10px 10px"
    height: "76px"
  icon-tile:
    backgroundColor: "{colors.sunken}"
    textColor: "{colors.navy}"
    rounded: "{rounded.tile}"
    size: "56px"
  status-chip-verified:
    backgroundColor: "{colors.ok-soft}"
    textColor: "{colors.ok}"
    rounded: "{rounded.pill}"
    padding: "3px 10px 3px 8px"
  status-chip-checking:
    backgroundColor: "{colors.wait-soft}"
    textColor: "{colors.wait}"
    rounded: "{rounded.pill}"
  status-chip-rejected:
    backgroundColor: "{colors.off-soft}"
    textColor: "{colors.off}"
    rounded: "{rounded.pill}"
  mini-score-bar:
    backgroundColor: "{colors.navy}"
    textColor: "{colors.surface}"
    rounded: "{rounded.row}"
    padding: "12px 16px"
  snackbar:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.surface}"
    rounded: "{rounded.toast}"
---

# Design System: VendorCredit

## Overview

**Creative North Star: "The Score in the Flag"**

The credit score is the hero. Every screen builds it, explains it, or shares it. The system is a phone app shell in the browser: a cool light-grey ground, white rounded rows, and one navy score card that carries the flag. The score card is the only dark, textured, animated surface on a screen. Everything else stays quiet so the number reads first.

The Thai flag provides the structure: navy for the hero and for primary actions, white for surfaces, and red held back for focus and the active tab. The score itself is drawn as an open ring whose fill runs red → orange → yellow → green (interpolated in OKLCH) up to the person's score, so bad, medium and good read at a glance. Temple gold marks the band chip and the rise delta. Type is Anuphan by Cadson Demak, one family for Thai and Latin, so bilingual headings share a single voice.

This is not a bank dashboard. There is no grid of equal metric tiles. Lists are explanations ("what's building your score"), and each row gives a reason, not a figure in isolation.

**Key Characteristics:**
- One navy hero per screen: the score ring tile on Home (collapsing into the compact score tile on scroll), the compact score tile pinned on Evidence.
- Gold belongs only to the score.
- Bilingual headings: English title, Thai subtitle beneath it in lighter grey at 400 weight.
- Generous phone-scale targets: 56px pills, 76px rows, 58px tabs.
- Motion only on the score: a count-up number, a ring that fills, and the scroll-driven collapse of the big tile into the compact tile.

## Colors

The palette is the Thai flag on a warm cream ground, plus temple gold for the score, all authored in OKLCH (`TOKENS` in `views/theme.py`, emitted as `--<name>` custom properties).

### Primary
- **Flag Navy** (`navy`): the score card, the mini score bar, primary pills, the selected segment, the active tab label, the score number on white (report). **Deep Flag Navy** (`navy-2`) is for hover and pressed states and the navy stripe of the flag band.

### Secondary
- **Score ring** (`ring-red`, `ring-orange`, `ring-yellow`, `ring-green`): the ring fill only, as one OKLCH conic gradient from 300 (red) to 850 (green). The fill stops at the score, so the colour at its tip is the score's verdict.
- **Temple Gold** (`gold`): active onboarding steps, the band chip (with navy text), the "+N" rise delta on navy, text selection. Gold sits on navy or carries navy text. It never appears as text on white.

### Tertiary
- **Flag Red** (`red`): the 3px focus ring, the active tab's icon, and the outer stripes of the flag band. Nothing else.

### Neutral
- **Cool Grey Ground** (`canvas`): the page.
- **White** (`surface`): cards, rows, secondary pills, the tab bar (at 94% with blur).
- **Well Grey** (`sunken`): icon tiles, disabled (already added) rows.
- **Navy-Black Ink** (`ink`): body text and the snackbar background. **Ink 2** (`ink-2`, about 7:1 on canvas) for secondary text, **Ink 3** (`ink-3`, about 5:1 on white) for meta text, Thai subtitles, chevrons and inactive tabs.
- **Hairlines** (`hair`, `hair-strong`): alpha navy borders and dividers that blend into any ground.

### Status
- **Verified** (`ok` on `ok-soft`), **Checking** (`wait` on `wait-soft`), **Not counted** (`off` on `off-soft`). These are only for evidence state chips and the points column.

### Named Rules
**The Gold Is the Score Rule.** Temple gold marks the score's band and its rise, and nothing else. If it isn't about the number, it isn't gold.

**The Ring Speaks Traffic Light Rule.** Red, yellow and green appear only in the score ring. Everywhere else, status uses the ok/wait/off pairs with an icon and a word.

**The Red Is a Signal Rule.** Flag red is used only for focus, the active tab icon and the flag band. It is never used for buttons, errors or decoration.

**The Alpha Border Rule.** Every border and divider is `hair` or `hair-strong` (alpha navy). There are no solid hex borders.

## Typography

**Display, Body and Label Font:** Anuphan (Cadson Demak, variable 100–700, self-hosted from `static/fonts` in Thai, Latin and Latin-ext subsets), falling back to -apple-system, Sukhumvit Set, Thonburi, Noto Sans Thai.

**Character:** a single humanist Thai+Latin family. Headings are tight and slightly heavy (650) with negative tracking. Thai subtitles are lighter (400) and greyer, so they read as a translation under the English, not as a competing heading.

### Hierarchy
- **Display** (700, 4.2rem, lh 1, -0.04em, tabular figures): the score number inside the ring only. The compact tile uses 1.75rem and the report uses 3rem with the same treatment.
- **Headline** (650, 1.6rem, -0.025em): screen titles. The Home greeting is 1.45rem.
- **Title** (650, 1.2rem, -0.015em): card and section headings.
- **Body** (600, 1.02rem, lh 1.3): row titles and points. Body-sub (400, 0.88rem, ink-2) for row explanations.
- **Thai subtitle** (400, 0.85rem, ink-3, `lang="th"`): directly under an English heading.
- **Label** (600, 0.78–0.85rem): chips, tab labels, gauge labels (500).

### Named Rules
**The Tabular Score Rule.** Every number that changes (score, points, report values) uses `font-variant-numeric: tabular-nums` so a count-up never shifts the layout.

**The Translation Sits Beneath Rule.** Thai text goes under its English heading at 400 weight in ink-3. It is never placed above the heading as a label.

## Layout

A single phone column, max 480px, with an 18px gutter and 108px bottom padding plus the safe-area inset, so content clears the fixed tab bar. Vertical rhythm is a 16px stack gap between tiles, 10px between evidence rows in a group, and 28px above a section heading (16px below). Full height uses `100dvh`. The tab bar is fixed to the bottom, full-bleed, and centres its 480px row. On Evidence, the mini score bar is sticky at the top, with a canvas gradient fade beneath it. The snackbar sits 86px above the bottom edge, as wide as the column.

The first viewport at about 412px: greeting with avatar and a Sample data chip, the navy score card, a full-width "Add evidence" pill, then the start of "What's building your score".

## Elevation & Depth

Depth is mostly tonal. Grey ground, white surfaces and grey wells do the layering. Shadows are ambient and navy-tinted. Only the two navy score surfaces get a real lift. Content cards use a near-invisible 1px contact shadow. The tab bar uses translucency and blur instead of a shadow.

### Shadow Vocabulary
- **Hero lift** (`0 18px 40px -22px oklch(29% 0.085 282 / 0.7)`): the score card.
- **Mini lift** (`0 12px 28px -16px oklch(29% 0.085 282 / 0.8)`): the sticky mini score bar.
- **Contact** (`0 1px 2px rgb(20 22 60 / 0.04)`; avatar 0.06): white cards.
- **Snackbar** (`0 12px 30px -12px rgb(20 22 60 / 0.5)`).

### Named Rules
**The Only the Score Floats Rule.** A visible lift is reserved for navy score surfaces. Everything else sits flat on the ground.

## Shapes

Soft and generous. Cards are 28px, rows 20px, icon tiles 10px, and pills are fully round. Nested radii follow outer radius minus padding: a 20px row with 10px padding holds a 10px tile. Chevrons and the "added" tick are drawn with 2px (tick 2.5px) CSS borders, not glyphs. The hero card clips a 240×120 repeating "เครดิต CREDIT" SVG texture (white at 5% opacity, rotated -14°) and ends in an 18px five-stripe flag band: red, white, navy (double height), white, red.

## Components

### Buttons
- **Shape:** full pill (999px), 56px minimum height, 600 weight at 1.05rem.
- **Primary:** navy fill, white text, no border. Hover changes to navy-2. Press scales to 0.98.
- **Secondary:** white fill, `hair-strong` border, ink text. Hover gives a navy border and navy text.
- **Focus:** 3px flag-red outline with a 2px offset (global).
- Transitions use background and border at 160ms ease-out, and transform at 140ms `--ease`.

### Chips
- **Band chip:** gold fill, navy 650 text, pill, 5px 12px padding, reading "Label · Band".
- **Status chips:** pill, 0.8rem 600 weight, a 14px SVG icon at stroke 2.25, soft fill with matching ink (verified, checking, not counted).
- **Sample chip:** off-soft pill with off text, 0.78rem. Every synthetic screen carries one.

### Cards / Containers
- **Corner Style:** 28px. **Background:** white. **Border:** 1px `hair`. **Padding:** 22px. **Shadow:** contact.
- Lists inside cards are divided by 1px `hair` top rules (none on the first row), with 12px row padding and a 14px gap.

### Evidence Rows (signature)
Buttons restyled as list rows: 20px radius, 76px minimum height, white with a `hair` border, a 56px sunken icon tile (Material Symbol, 26px, navy), a 600 title with a 400 ink-2 subline, and a CSS chevron at the right. Once added, a row is disabled, turns sunken with a white tile, and its chevron becomes a green tick. Checking and not-counted rows show no tick.

### Segmented Control
Pills at 44px with `hair-strong` borders and ink-2 text. The selected segment is navy with white text.

### Navigation
A fixed bottom tab bar (Home, Evidence, Profile): white at 94% with `saturate(1.4) blur(14px)` and a `hair` top border. Tabs are 58px with a 26px icon over a 0.78rem 600 label in ink-3. The active tab has a navy label and a flag-red icon, with no pill or background.

### Score Card (signature)
Navy with the text texture and flag band. The top row holds a 500 label in white at 78% and the rise delta. Centred below is the score ring: a 232px open ring (270°, gap at the bottom, 16px thick) on a white-13% track. The OKLCH red → yellow → green fill runs from a round red cap at bottom-left up to a white knob at the score. 2px checkpoint lines sit just inside the ring at 550, 650 and 750. Inside the ring are "Credit score", the count-up number and "out of 850". The gold band chip sits in the ring's bottom gap. On Home, scrolling fades and scales the tile away (60–340px) while the compact tile slides in at the top (300–380px), using CSS scroll-driven animations with no JavaScript. Before a first score, it shows a 1.7rem 650 prompt and 8px step bars (gold when done).

### Compact Score Tile

A navy 20px-radius rectangle with a 52px version of the ring (band letter inside) on the left, then "Your credit score is" over the 1.75rem count-up number, and the gold band chip on the right. Used pinned on Evidence and as the collapsed Home tile.

### Mini Score Bar (superseded by the compact score tile)
A sticky navy bar on Evidence: 20px radius, 12px 16px padding, a 1.9rem count-up number, a gold delta and the band chip.

### Snackbar
Streamlit toasts restyled: ink background, white text, 16px radius, as wide as the column, sitting above the tab bar.

### Motion
- **Count-up:** `@property --vc-n` (integer) animated from `--from` to `--to` over 1100ms `cubic-bezier(0.16, 1, 0.3, 1)` and rendered via `counter()`.
- **Ring fill:** `--vc-fill` (a registered `<angle>`) animates from `--fill0` to `--fill` with the same 1100ms ease. The knob rides the same property.
- **Delta rise:** 700ms, translateY 6px and blur 3px to rest.
- **Reduced motion:** all three are removed, and the counter jumps to its final value.

### Icons
Inline SVGs (`icon()` in `views/theme.py`): 24-unit grid, round caps and joins. Stroke is 2.0 next to 500–600 text and 1.75 next to 400 text; chips use 2.25 and the delta 2.5. Material Symbols Rounded (Streamlit's bundled cut) is used for row tiles, tabs, pills and toasts. That font is a static 400 weight, so the rule that icon stroke matches text weight cannot be applied to it. This is a platform limit, not a choice.

## Do's and Don'ts

### Do:
- **Do** author new colours as OKLCH entries in `TOKENS`, and interpolate any gradient `in oklch`.
- **Do** use `hair` or `hair-strong` alpha borders, never solid hex.
- **Do** derive nested radii as outer minus padding (row 20 − 10 = tile 10).
- **Do** keep one navy score surface per screen, carrying gold for the score and band.
- **Do** give every heading a Thai subtitle beneath it (400, ink-3, `lang="th"`). The current Thai wording is pending review by a Thai speaker.
- **Do** use tabular numerals for any changing number, and honour `prefers-reduced-motion`.
- **Do** flatten markdown HTML through the `md()` helper. Indented HTML becomes a code block in Streamlit.
- **Do** target Streamlit by `data-testid` and `st-key-*` classes. Headings sit inside `stHeadingWithActionElements`. Sticky positioning must go on the `stLayoutWrapper` (`:has(> .st-key-mini)`), not on the keyed element itself.

### Don't:
- **Don't** build a grid of equal metric tiles. The score is the hero, and lists explain it.
- **Don't** use gold for anything that isn't the score, or as text on white.
- **Don't** use flag red for buttons, errors or decoration. It is reserved for focus, the active tab icon and the flag band.
- **Don't** lift white cards with real shadows. Only navy score surfaces float.
- **Don't** put Thai or any label above a heading as a kicker. Translations go beneath.
- **Don't** use `100vh`. Use `100dvh`.

## Update, 28 Nov 13:45: cream ground, lifted tiles, Liquid Glass tab bar

- **Ground:** warm cream (`canvas` oklch(96.4% 0.019 84), `sunken` oklch(94.3% 0.016 82)). Hairlines and shadows are tinted warm (rgb 70 50 20), not navy.
- **Lift:** white tiles and evidence rows carry a layered warm shadow (`--lift`, `--lift-sm`) and a white hairline edge, so they sit visibly above the cream. Added rows drop their shadow because they're done.
- **Hero glow:** the navy score tile adds two soft OKLCH radial glows (green top-right, orange bottom-left) that echo the ring's colours.
- **Tab bar:** a floating 999px capsule (max 420px, 12px above the safe area) in Liquid Glass: a translucent white gradient, `backdrop-filter: blur(24px) saturate(1.8)`, a specular inset top edge and a soft drop shadow. The selected tab is an oval lens of brighter glass with its own highlight and shadow. Its icon turns flag red, and the labels stay monochrome. Glass is used **only** here (Apple's functional-layer rule). Reduce Transparency and Increase Contrast switch the bar to solid white.
- Re-tapping the selected tab keeps the current tab, because the segmented control can be deselected.

## Update, 28 Nov 14:00: sliding lens, collapsing tab bar, clearer glass

- **Clearer glass:** the fill goes from white 30% to white 12%, with `blur(12px) saturate(1.9) brightness(1.04)`, and the rim light sits on both the top and bottom edges.
- **Sliding oval:** one glass lens (`[role=radiogroup]::before`) sits behind the three tabs and slides to the selected one using `--i` (set via `:has(button:nth-of-type(n)[aria-checked=true])`) with a 460ms spring (`--spring: cubic-bezier(0.34, 1.3, 0.64, 1)`). The buttons themselves are always transparent.
- **Collapse:** scrolling down more than 8px (past 60px from the top) collapses the capsule into a 68px glass circle at the bottom centre that shows only the current tab's icon. Scrolling up, returning to the top, or tapping the circle expands it again. The direction detection is a small script injected through `components.html` into the parent document (`app.py`, `NAV_JS`), because CSS can't read scroll direction. Reduced motion removes the springs.
- Streamlit 1.67 logs a deprecation warning for `components.v1.html`, but it still works on the pinned version.

## Update, 28 Nov 14:45: Profile report card and spacing

- **Spacing root cause:** Streamlit sets `margin-bottom: -16px` on every `stMarkdownContainer`, which cancelled the stack gap so tiles touched. `[data-testid="stMarkdownContainer"]:has([class*="vc-"]) { margin-bottom: 0 }` restores it. Rhythm: **16 / 10 / 28.**
- **Score report card (Profile):** a navy card like the Home hero (texture, OKLCH glows, flag band) that reads as a document. It has an issuer line ("VendorCredit score report") and a translucent *Sample* chip. Below that, a 112px ring (`vc-ring-md`, 10px stroke, **no ticks**, because they read as a minus sign beside the number) holds the score and "of 850", next to the name, then the kind and place on two lines, then the band chip. A strip below (`max-content` first column, `nowrap` values) shows Issued / Verified / Not counted. Unscored: a "N to go" circle, a "Not yet scored" chip and **Issued: Not yet**.
- **Profile order:** report card → Download pill (`--sunken` with ink-3 text when disabled) → *What your report includes* (44px tiles by group) → *Left out of your score* (44px tiles) → privacy note → *Demo person* pills (Somchai / Nok / New user, one row at 360px).
- The selected tab's label is navy; only its icon is red.

## Update, 28 Nov 15:00: Report tab and PDF statement

- **Fourth tab: Report** (`:material/summarize:`). The glass lens is now `calc((100% - 12px) / 4)` wide, with `--i` up to 3.
- **Report page:** title "Your statement" with Thai subtitle → a navy *statement card* (same object language as the Profile report card: period, then a 2×2 grid of Bills on time / Housing on time / Business sales / Credit score, plus the flag band) → **Download PDF statement** pill → one white card per section (Bills, Housing, Business sales, Left out, Things you own) showing the latest 3 rows (item, date · payee, amount, status chip) and "+ N more in the PDF".
- **PDF statement** (`views/report_pdf.py`, fpdf2 + HarfBuzz shaping, Anuphan TTF at `static/fonts/Anuphan.ttf`): A4, a navy 30mm header with the five-stripe flag band and the name/kind on the right, a cream rounded summary panel with four metrics, then a table per section (sunken header row, zebra rows, status text in ok/wait/off colours, notes under Late/Excluded/Checking rows). Every page has the footer "SAMPLE DATA · Not a real statement · Issued … · Page n of N".
- **Data:** `views/ledger.py` is a labelled placeholder that turns added evidence into dated payments. It has no payer names or account numbers, and sales appear only as monthly totals.

- **Send to a bank** (Report): a white tile (`st-key-panel-send`) with a heading and Thai subtitle, a 52px white dropdown (bank names in English · Thai), a lock note stating what is shared and that it's a demo, a primary *Send statement* pill (disabled until a bank is picked), and a *Sent to* list (44px tile, bank, time · ref, green *Sent* chip).

## Update, 28 Nov 15:35: Settings, full Thai, sign-out

- **Fifth tab: Settings** (`:material/settings:`). The menu is now `min(440px, 100vw − 20px)` wide, the lens is `(100% − 16px) / 5`, and labels are 0.72rem.
- **Settings page:** white panels (`[class*="st-key-panel-"]`, the same tile as Send to a bank), in this order: Language (English / ไทย pills) → PromptPay (a 10-digit mobile field; once linked it shows a masked `08x-xxx-1234` with a green *Linked* chip and *Unlink*) → Banks with access (each shared bank with *Revoke*) → Notifications (two toggles with help) → Your data (PDPA line, *Download my data* as JSON, *Delete my data* with a two-step confirm and a red final button) → Help & about → **Sign out** (a red-outlined pill, `[class*="st-key-danger-"]`).
- **Signed out:** the menu is hidden. A centred navy lock mark, "You're signed out", a reassurance line, a *Sign in again* primary pill, and "Demo: no password is needed".
- **Language:** all copy goes through `views/i18n.py` (`t()`, `tp()` for plurals, `fdate()` for Thai dates with Buddhist-era years, `tr_label()` for generated statement rows). In Thai mode, the small Thai subtitles under English headings are hidden because the heading itself is Thai. The PDF statement stays in English.

## Update, 28 Nov 15:55: proof-required evidence

- **Rule:** no evidence counts without a verified proof (`views/verify.py`). Evidence rows are no longer tappable; Home suggestions open the Evidence tab.
- **Evidence tab order:** pinned compact score → title → *Upload a document* panel (dashed cream dropzone, then a result box: green `ok-soft` or red `red-soft` with a ✓/✗ check list) → *Link a bank app* panel (bank pills; selecting one shows a sunken consent box with what is shared read-only, and an *Allow read-only access* primary pill) → one tight card per group (icon tile, title, "Proof: file" or "Needs proof: …", chip or "+pts") → *Your uploads* (each proof with source, time, chip and, for failures, its check list).
- Check list: 15px check/x icons in `ok` / `red`, bold label, then the detail in ink-2.
