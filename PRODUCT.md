# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Local Python 3.11+ Streamlit app (`app.py`, `views/`) with Plotly charts, per MASTER.md. Runs offline on the pitching laptop from seeded synthetic data.

## Users

- **Primary: a Bangkok street vendor** (demo persona Somchai, noodle stall) who has months of PromptPay QR receipts but no payslip. Their job: understand what their sales history says about them, see what a lender might offer for a specific purchase (a ฿12,000 cart), know the monthly cost, and take an explained profile to a lender of their choice.
- **Secondary: a loan officer at a licensed lender**, the prospective buyer of the assessment. Their job: review thin-file applicants quickly, see unusual patterns with the measurements behind them, inspect business collateral evidence, and see portfolio exposure.

## Product Purpose

VendorCredit turns a small merchant's business receipts into an explained, portable credit profile. Success in the demo: the audience can answer, in Somchai's shoes, "Can the offer cover the cart, and what would I repay each month?" Success in a pilot: less reviewer time per case and more thin-file applicants assessable.

## Positioning

The vendor sees and keeps the same dated explanation the lender sees, and can choose to give it to another reviewer. Merchant-wallet lenders (e.g. Mae Manee, Ascend Nano) keep the assessment inside their own app.

## Operating Context

- Presented live on an **Android phone** (Chrome, opening the Streamlit app served from the laptop over Wi-Fi) to hackathon judges (TSIN × OpenAI Codex Hackathon, Financial Inclusion track, 28 Nov 2026), likely mirrored to a projector. The layout is mobile-first (about 360–412 px wide) and must also work on the laptop. Adi drives the demo; the timed segments are in MASTER.md.
- Two workspaces in one app: Merchant and Lender. Both read the same backend result (`load_demo`, `export_profile`); the UI computes no scores, terms or decisions.

## Capabilities and Constraints

- Statuses: `illustrative_offer`, `manual_review`, `no_offer`, `insufficient_history`. Each has a next step. Review and missing history never show an amount.
- Offer always shows amount, term, rate basis, monthly payment and the assumed budget together, with the coverage period, source and synthetic-data label.
- Collateral (supported_owned / leased_or_third_party / unverified) is lender-only context, outside the score and the terms.
- Up to three plain-language reasons per score, each grounded in a measured quantity and period.
- Keyboard selection and projector-sized text on the pitching laptop.

## Brand Commitments

- Working title: VendorCredit. Team: The Claudians of the Galaxy.
- English primary, with Thai subtitles on key headings.
- Fictional shop names only. Every data screen is labelled as synthetic.

## Evidence on Hand

- Seeded synthetic fixtures (Diya, `src/data.py`, `src/scenarios.py`): S01–S09 stores, window May–Oct 2026, as-of 2026-10-31.
- No real users, lenders, testimonials, adoption figures or market-size claims are verified. Do not invent any.

## Product Principles

1. The vendor's question comes first: cart price, offer and monthly payment on one screen.
2. Every number carries its basis: the period, the source and the assumption.
3. No offer is still an answer: every status ends in a concrete next step.
4. Same data, two readers: what the lender sees, the vendor can see and take away.
5. Privacy by omission: no owner, customer or payer-level data on screen or in the export.

## Accessibility & Inclusion

- Projector legibility: large type, high contrast, light theme.
- Full keyboard operation of store and workspace selection.
- Status is never shown by colour alone.
