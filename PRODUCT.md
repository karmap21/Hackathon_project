# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Local Python 3.11+ Streamlit app (`app.py`, `views/`) served from the laptop and opened on an Android phone. Self-hosted fonts so it runs offline.

## Users

- **People and small businesses with no credit score**: for example a Bangkok noodle-stall owner (Somchai) or a delivery rider (Nok). They pay bills, rent or a mortgage and own things, but they have no credit history a bank can read.
- Their job: add evidence (utility and phone bills, rent or mortgage payments, collateral such as a motorbike registration book, a land title deed or gold, and business QR receipts), see a credit score built from it, understand what built it, and share a score report with a lender they choose.

## Product Purpose

VendorCredit generates a credit score for people without one, from evidence they already have. **The credit score is the centre of the product.** Success in the demo: a judge watches a person add evidence and sees the score rise, with a plain reason for each point.

## Positioning

The person builds and owns their score from everyday payments and assets, sees exactly which evidence counts and why, and chooses who sees the report.

## Operating Context

- Presented live on an **Android phone** (Chrome, opening the Streamlit app served from the laptop over Wi-Fi), probably mirrored to a projector. Phone-first layout (360–412 px). TSIN × OpenAI Codex Hackathon, Financial Inclusion track, 28 Nov 2026.
- Adi owns UI and UX only. Scoring in the UI is a labelled placeholder (`views/score_stub.py`) until the backend scorer is wired in.

## Capabilities and Constraints

- Screens: Home (score hero, what's building it, needs attention, raise it next), Evidence (simulated upload of sample documents, your evidence list), Profile (score report download, demo person switch). Bottom tab bar.
- Upload is simulated with sample documents, as decided by Adi on 28 Nov.
- No lender workspace (dropped by Adi on 28 Nov).
- Evidence states: Verified (counts), Checking (counts once confirmed), Not counted (with how to fix).
- A first score needs at least 2 verified pieces of evidence.
- MASTER.md still describes the earlier receipts-and-offer plan. Adi is aligning the team.

## Brand Commitments

- Working title: VendorCredit. Team: The Claudians of the Galaxy.
- English primary, with Thai subtitles on key headings.
- Thai flag colours (navy, red, white) plus temple gold, chosen by Adi.
- Fictional shop names only. Every data screen is labelled as synthetic.

## Evidence on Hand

- Seeded synthetic fixtures (Diya, `src/data.py`, `src/scenarios.py`): S01–S09 stores, window May–Oct 2026, as-of 2026-10-31.
- No real users, lenders, testimonials, adoption figures or market-size claims are verified. Do not invent any.

## Product Principles

1. The score comes first: it is the first thing on screen and the thing that visibly changes.
2. Every point has a reason a person can read ("12 months of on-time electricity payments").
3. Nothing is silently ignored: evidence that doesn't count says why and how to fix it.
4. The person owns the report and chooses who sees it.
5. Privacy by omission: only summaries leave the phone.

## Accessibility & Inclusion

- Projector legibility: large type, high contrast, light theme.
- Full keyboard operation of store and workspace selection.
- Status is never shown by colour alone.
