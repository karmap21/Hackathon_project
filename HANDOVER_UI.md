# UI handover: VendorCredit app (Adi)

**For:** Karma, Rishabh, Yash, Diya · **Written:** Sat 28 Nov 2026, 14:15 (updated 14:35: Profile redesign, spacing fix) · **Branch:** `adi/ui` · **Open PR:** [#7](https://github.com/karmap21/Hackathon_project/pull/7) → `main`

This file covers what the UI does, how to run it, how the backend plugs in, and what's still open. The design system is in [DESIGN.md](DESIGN.md) and every AI-assisted step is in [ADI_AI_LOG.md](ADI_AI_LOG.md).

---

## 1. Where things stand

| | Status |
|---|---|
| **Merged to `main`** | The score-first redesign (PR #4). Karma then adopted it as the shared merchant UI (PR #6) |
| **Waiting in PR #7** | The polish pass, the score ring, the Liquid Glass menu, demo links and DESIGN.md. Merges cleanly. **Karma: please merge before rehearsal** |
| **Score** | ⚠️ **Placeholder.** `views/score_stub.py` turns evidence into a score so the screens work. Yash's real scorer is not connected yet (see §5) |
| **Tested** | Every screen checked at phone size (412 px) in a browser. The app loads on a real Android phone through the public link, and Adi approved the ring and the menu on the phone |
| **Not tested** | Running against the real backend; a Thai speaker checking the Thai text; iPhone Safari |

---

## 2. What the product is (Adi's direction, 28 Nov)

**VendorCredit gives people and small businesses with no credit score a score built from evidence they already have:** bills, rent or mortgage payments, collateral and business QR sales. **The credit score is the centre of the app.** It's phone-first and shown on an Android phone at the pitch. There is **no lender screen**: lending is a downstream use of the report. The original merchant + lender plan is in MASTER.md; Karma updated MASTER.md to "the shared UI is Adi's merchant app with Home, Evidence and Profile".

---

## 3. The screens

A bottom menu switches between five screens:

| Screen | What's on it |
|---|---|
| **Home** | Greeting ("Good morning, Somchai", plus a *Sample data* tag). A **big navy score tile** with an open ring that fills red → yellow → green up to the score, checkpoint lines at 550 / 650 / 750, the number counting up, and a band badge ("Fair · C"). An **Add evidence** button. *What's building your score* (top 3 reasons with points). *Needs attention* (evidence that doesn't count, with how to fix it). *Raise your score next* (tappable suggestions). Scrolling down collapses the big tile into a **compact tile** ("Your credit score is 566") pinned at the top |
| **Evidence** | **Nothing raises the score without proof.** *Upload a document*: a PDF is read and checked (type, account-holder name, issuer, at least 3 dated months); each check shows ✓/✗ with the reason, and failures add 0. *PromptPay history*: two slots, **Money in · from customers** (counts as business sales) and **Money out · to businesses** (new *Payments to suppliers* evidence); the same transaction-history PDF works in both. Direction comes from the running balance, and family, own-account, wage, bill and shopping lines are set aside. *Link a bank app* (Bangkok Bank, Kasikornbank, SCB, Krungthai): a simulated read-only consent screen, then 6 months of statements imported through the same checks (demo, no real connection; revoke in Settings). *What counts*: each evidence type shows its proof file or what proof it needs. *Your uploads*: every check, passed or failed. Somchai and Nok's starting evidence is shown as proof on file |
| **Report** | *Your statement*: a navy summary card (period, bills on time, housing on time, business sales, score), **Download PDF statement** (A4, multi-page, Thai rendered properly), then **Send to a bank** (a dropdown of Bangkok Bank, Kasikornbank, SCB, Krungthai, HSBC and Barclays → Send → reference number and a 'Sent to' list; **demo only, nothing is sent**, and the partners are labelled illustrative), then preview cards per section with the latest 3 payments. The data comes from `views/ledger.py`, a placeholder that should be replaced with Rishabh's verified bills and the accepted sales |
| **Settings** | Language (English / **full Thai**), PromptPay link (demo, number masked) plus a shortcut to the PromptPay uploads, banks with access (revoke), notifications, your data (download JSON, delete with confirm; PDPA), help & about, **Sign out** (signed-out screen, sign in again). All demo-only: nothing connects to real accounts |
| **Profile** | Leads with a navy **score report card**, a shareable object: a medium ring with the score, name, kind, band, and an *Issued / Verified / Not counted* strip. Then **Download score report** (a .txt file, greyed out until there's a score). *What your report includes*: Bills / Housing / Income / Collateral with counts and points. *Left out of your score*: each excluded item with its reason. A privacy note. *Demo person* switch last (Somchai · stall / Nok · rider / New user) |

**Menu:** a floating Liquid Glass capsule. A glass oval slides to the selected tab. Scrolling down collapses it into a glass circle showing the current tab's icon; scrolling up or tapping the circle expands it.

**Look:** Thai flag navy and red, temple gold for the score badge, a warm cream background, and white tiles with soft shadows. The typeface is Anuphan (Thai + Latin), bundled offline. English first, with Thai subtitles under key headings.

### The pitch beats it supports

| MASTER.md segment | How to show it |
|---|---|
| Adi: "show which receipts qualified" | Evidence → Income → *PromptPay QR sales*: "182 business sales qualified" |
| Diya: personal transfer excluded, score unchanged | Evidence → Income → tap *Transfer from a relative*. Snackbar: "not counted. Your score stays at 566", and the item shows *Not counted* |
| Finish on the merchant's report | Profile tab |
| Score rises with evidence | Add *Rent payments* (+48), *Water bill* (+22) and *Motorbike registration book* (+20): 566 → 656, crossing from **Fair to Good** |

---

## 4. How to run it

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py --server.address 0.0.0.0
```

Open http://localhost:8501. `requirements.txt` pins `streamlit`, `fpdf2` and `uharfbuzz` (for the PDF). **Karma owns dependencies:** add the backend's packages when it's wired in.

**On a phone:** campus Wi-Fi blocks phone-to-laptop connections. The laptop's address is `192.0.0.2`, an IPv6-only translation address, so the local network URL won't open. Use a public tunnel instead:

```bash
brew install cloudflared
cloudflared tunnel --url http://localhost:8501
```

It prints an `https://….trycloudflare.com` link that works on any device. The laptop and both commands must stay running, and the link changes on every restart. For a permanent link, deploy `app.py` from this repo on share.streamlit.io (Python 3.12).

### Demo links: open the app straight into a state

Add these to the app URL. Each applies once per browser session, so open the link in a **new tab** to reset the demo.

| Link | State |
|---|---|
| `?persona=somchai` | Somchai, 566 Fair (default) |
| `?persona=somchai&tab=Evidence&add=rent` | Score has just risen to 614 (+48) |
| `?persona=somchai&tab=Evidence&add=transfer` | Personal transfer not counted, still 566 |
| `?persona=somchai&tab=Profile&add=rent&add=water&add=motorbike` | Report at 656, Good · B |
| `?persona=nok` | Rider whose water bill is in the landlord's name (Not counted) |
| `?persona=new` | First run: "Add 2 more pieces of evidence…" |

Add `&lang=th` to open in Thai. Add `&still=1` to turn the count-up animation off (used for screenshots). Evidence IDs for `add=` are: `elec water phone rent mortgage receipts transfer motorbike gold land water_other`.

---

## 5. Code map and how the backend plugs in

| File | What it does |
|---|---|
| `app.py` | Page setup, demo-link handling, the three tabs, the bottom menu, and a small injected script that collapses the menu on scroll |
| `views/screens.py` | All three screens and their parts: `hero()` (score tile), `ring()`, `compact()`, `evidence_item()`, `_row()`, `profile()`, `_report()` (the downloaded text) |
| `views/theme.py` | **All styling.** Colour tokens in OKLCH (`TOKENS`), injected CSS, inline SVG icons. Styles Streamlit widgets by `data-testid` and `st-key-*` |
| `views/ledger.py`, `views/report_pdf.py` | ⚠️ Placeholder ledger of dated payments built from the evidence, and the PDF statement generator (fpdf2 + uharfbuzz, `static/fonts/Anuphan.ttf`) |
| `views/score_stub.py` | ⚠️ **Placeholder scoring and sample data:** `CATALOGUE` (evidence types, points, status, Thai names), `PERSONAS`, `score()` |
| `static/fonts/` | Anuphan web fonts, served by Streamlit static serving (`.streamlit/config.toml`) |
| `DESIGN.md`, `.impeccable/design.json`, `PRODUCT.md` | The design system and product context |

### The contract the screens read

The screens only call `score(evidence_ids)` and read this result:

```python
@dataclass
class ScoreResult:
    score: int | None            # 300–850, None if not enough evidence yet
    band: str | None             # "A" | "B" | "C" | "D"
    band_label: str | None       # "Excellent" | "Good" | "Fair" | "Building"
    counted: list[str]           # ids of evidence that counted
    contributions: list[tuple[str, int]]  # (evidence id, points), biggest first
    needed: int                  # how many more items are needed for a first score
```

The placeholder rule is: 450 + points for each **verified** item, clamped to 300–850, with at least 2 verified items. The bands are A ≥ 750, B ≥ 650, C ≥ 550, D below 550, matching MASTER.md's policy bands.

**To plug in the real scorer (Karma / Yash):** replace `score()` in `views/score_stub.py`, or make it call the pipeline, so that it returns `ScoreResult`. Each evidence item's display text (title, Thai name, detail line, reason sentence, status) lives in `CATALOGUE`. If the backend produces its own reasons or statuses, map them into those fields or tell Adi, and the screens will follow. The old merchant + lender screens that read `load_demo()` / `DemoData` were removed when Adi changed direction, so nothing in the UI currently imports `src/`.

---

### Spacing (fixed 14:30)
Streamlit gives every markdown block `margin-bottom: -16px`, which silently cancelled the gap between tiles on every screen. `views/theme.py` cancels it for our HTML tiles. Keep this rhythm when adding anything: **16px between tiles, 10px between rows in a group, 28px above a section heading.**

### Diya's live-demo packs (data/live-demo on her branch)
The checker accepts Diya's three packs. Open the app as the matching person (`?persona=demo01`, `demo02` or `demo03`, or Profile → Demo person → Mali / Niran / Pim); each starts with no evidence. Upload the pack's PDFs:
- **demo01 · Mali:** bills paid on time → each verified, full points. Statement (9 months) verified, with family gifts and own-account moves flagged as excluded.
- **demo02 · Niran:** bills paid 5–8 days late → verified but 0 points (lateness earns nothing). Statement (12 months) verified.
- **demo03 · Pim:** bills unpaid → overdue, 0 points. Statement (3 months) verified, family transfers and the loan disbursement excluded.
Uploading Mali's bill as Somchai fails the name check: a good live "this isn't your document" moment.

### PDFs that pass the checks (for Diya's demo files)
The checker is in `views/verify.py`. A PDF passes when **all** of these hold:
1. **It has a text layer.** It's exported or printed to PDF, not a scan or photo, which fails with "No text found".
2. **The document type is recognisable** from its words (English or Thai):
   - electricity: `electricity` / `ค่าไฟฟ้า`
   - water: `water` / `ค่าน้ำ` / `ประปา`
   - phone: `postpaid` / `mobile` / `ค่าโทรศัพท์`
   - rent: `rent` / `ค่าเช่า`
   - mortgage: `mortgage` / `home loan` / `สินเชื่อบ้าน`
   - bank statement: `statement` / `รายการเดินบัญชี`
   - ownership: `vehicle registration`, `gold`, `title deed` / `โฉนด`
3. **The issuer is named:** MEA or PEA (electricity), MWA or PWA (water), AIS, True or dtac (phone), a landlord or receipt (rent), a bank name (statement or mortgage), the Department of Land Transport (motorbike), a gold shop (gold), the Land Department (deed).
4. **The account holder's full name appears**, exactly `Somchai Jaidee` (or `สมชาย ใจดี`) or `Nok Srisuk` (`นก ศรีสุข`). The *New user* persona accepts any name.
5. **Bank statements: at least 3 different months** have dates, written as `15/05/2026`, `2026-05-15`, `May 2026` or `พ.ค. 2569` (Buddhist-era years are understood). Ownership documents only need one date.
6. **Bills need a due date and a paid date** (one month per bill is enough; on one line or on separate `Payment due` / `Payment posted` lines) (electricity, water, phone, rent, mortgage), e.g. `Due 15/05/2026  Paid 10/05/2026  THB 512.00`, or in Thai `ครบกำหนด 15 พ.ค. 2569 ชำระเมื่อ 9 พ.ค. 2569 จำนวน 505.00 บาท`. A line with `Unpaid` / `ค้างชำระ` counts as overdue. At least 3 such payments are required. Paid after the due date means late, and the number of days late is recorded.
7. **Optional, bank statements only:** lines containing `personal transfer` / `transfer from` / `โอนเงินจาก` are counted and shown as *excluded*. This is the pitch's "personal transfer doesn't count" beat.

A good failing example for the demo is the same bill with a different name: it fails only on "Name matches account holder". Mark every file **SAMPLE**.

### Bill payment records for Yash (due vs paid)
`views/verify.py › bill_rows(proofs, vendor_id)` returns one row per bill payment in MASTER.md's **Business bills** shape: `vendor_id, bill_id, bill_type, period, due_date, paid_date, amount_thb, payee, account_matches_shop, evidence_ref`, plus `verified` (the proof passed every check), `on_time` and `days_late`. Yash's bill-regularity scoring should read only `verified = True` rows, as MASTER.md says. In the app, `st.session_state.proofs` holds the proofs; *Download my data* (Settings) includes these rows as `bill_payments`. **Until Yash's scorer is wired in**, the placeholder scales each bill's points by its on-time share, e.g. 5 of 6 on time gives a water bill +18 instead of +22.

## 6. Decisions made today (and why)

| Decision | Why |
|---|---|
| Streamlit, opened on a phone (not a native Android app) | Fastest path that keeps the team's Python backend. Android/Kotlin was considered and rejected for time |
| Score-first, no lender view | Adi's product call: the score is the product, and lending is a downstream use of the report |
| Simulated upload with sample documents | Reliable on stage; real file parsing is out of scope by 17:30 |
| Thai flag colours, cream background, Liquid Glass menu | Adi's visual direction, from two reference images |
| Glass only on the menu | Apple's Liquid Glass guidance: glass belongs on floating controls, never on content cards |
| Red, yellow and green only in the score ring | Keeps the traffic-light meaning attached to the score. Everything else uses icon + word statuses |
| Every screen labelled "Sample data" | The data is synthetic; judges shouldn't mistake it for real outcomes |

---

## 7. Open items and asks

| Who | What |
|---|---|
| **Karma** | Merge PR #7. Connect the real score to `score()` (§5). Add backend dependencies to `requirements.txt`. Decide whether we deploy to Streamlit Cloud |
| **Yash** | Your scorecard on `yash/scoring` scores fixture shops from sales and bills. The UI scores a list of evidence the user taps. Agree with Karma how to bridge them (e.g. map your factor points such as `bills_points` and `regularity_points` onto the UI's evidence rows, or have `score()` call your model for the selected persona's shop). Confirm the reason sentences fit `ScoreResult.contributions` |
| **Rishabh** | The deck can use phone captures of each state: open the demo links in §4. PNGs are on Adi's laptop in `pitch/screens/` (not committed). Note that MASTER.md still treats bills as lender evidence that doesn't change the score, while the UI scores them; agree which story the pitch tells |
| **Diya** | The transfer beat is on Evidence → Income (§3). The fixtures' S01–S10 shops aren't used by the UI yet; it uses its own Somchai / Nok / New user sample |
| **Team decision** | Rishabh's latest MASTER.md (branch `rishabh/intake-review-policy`) says collateral gets a **value estimate kept outside the score**, while the UI's placeholder gives collateral points (motorbike +20, gold +15). Decide which story the pitch tells. If collateral stays outside, set those items' points to 0 in `CATALOGUE` and show the estimate instead. The same MASTER.md has Yash scoring **bill regularity**, which supports the score-from-bills story |
| **A Thai speaker** | The app now has a **full Thai mode** (Settings → ไทย, or `?lang=th`). Every string is in `views/i18n.py` (`TH` dict): please read through it, especially the evidence names, reasons and the PDPA line. Also check the Thai subtitles: ที่มาของคะแนน, ต้องแก้ไข, เพิ่มคะแนนของคุณ, ค่าบิล, ที่อยู่อาศัย, รายได้, หลักประกัน, สิ่งที่อยู่ในรายงาน, ไม่นับรวมในคะแนน, plus the item names in `CATALOGUE` |

**Known limits**
- The menu's collapse uses `streamlit.components.v1.html`. Streamlit warns it's deprecated, but it works on the pinned 1.67.
- The scroll effects need a recent Chrome. On browsers without scroll-driven animations, the big tile simply doesn't collapse.
- The app restarts its demo state per browser session. Reload with a demo link to reset.

---

## 8. How AI was used (for the "Use of AI" criterion)

Adi built the UI with **Claude Code** (Claude Opus 5.5) using the `impeccable` and `apple-design` skills and Adi's own UI rules. [ADI_AI_LOG.md](ADI_AI_LOG.md) has every step with time, request, what the AI did, and how it was checked. Highlights for the pitch:

1. **An independent AI design review.** A fresh reviewer agent with no view of the build conversation scored the screens and returned 8 fixes. After they were applied it found 2 regressions, then signed off as *ship* on a second pass.
2. **Debugging the demo device.** The AI diagnosed why phones couldn't open the app (an IPv6-only campus network) and set up a public tunnel. Adi then confirmed it on a real Android phone.
3. **Verified by measurement, not by eye.** For example: the sticky score bar measured 10 px from the top after scrolling 900 px; the menu oval measured under each tab at 0 / 125 / 249 px; the score ring checked at four scroll positions.
