# VendorCredit pitch rehearsal

[Open the offline HTML slideshow](index.html). Use arrow keys to advance, N for notes and F for fullscreen. Adi drives throughout. Aim to finish at 2:50, leaving ten seconds for handoffs. Rehearse with slides alone until the merchant offer and lender review cases pass integration.

## Rishabh · 0:00–0:30 · Can Somchai finance his next noodle cart?

Meet Somchai. He sells noodles in Bangkok and needs twelve thousand baht for a new cart. Customers pay him by QR, so he has months of receipts. A lender still has to work out which payments were sales and whether the stall can carry a monthly repayment. VendorCredit turns those receipts into a business profile Somchai can explain and share.

*Handoff. Adi shows what the cart would cost. Background on Thai SME financing barriers*

## Adi · 0:30–1:15 · What would the cart cost each month?

Here’s Somchai’s decision in baht. Suppose the stall can spare fifteen hundred a month after paying business bills and existing debts. In this example, financing the whole cart costs about one thousand and sixty-six baht a month. That leaves four hundred and thirty-four baht. Somchai can decide whether that is enough room for a slow week. A lender would make the actual lending decision.

*UI slot 1. Once verified, show the merchant view with the same principal, payment and budget. Stay on this slide during rehearsal. Hand the explanation to Yash.*

## Yash · 1:15–1:50 · What can Somchai take to another lender?

Rishabh passes me the sales he can match to business evidence. From that ledger I look at how often the stall traded, how much sales varied and whether they rose or fell. The profile explains the score in terms Somchai can check against his own records. He can take that explanation to another lender. The repayment outcomes in our demo are synthetic. A pilot would tell us how well this works with real businesses.

*Demo cue. If the merchant screen is already open, point to one verified reason and the dated profile preview. Otherwise use the three rows here.*

## Diya · 1:50–2:20 · What if a personal transfer is entered as a sale?

These two cases have exactly the same tea sales. Adding a personal transfer should add zero to revenue. When the shop calls it a sale and the source evidence contradicts that claim, Yash still receives the same business ledger. The score should stay the same. The conflicting claim goes to a person for review before an offer goes out.

*UI slot 2. When the paired case passes, Adi shows the lender view. Point to the equal scores and the changed decision. Return to slide five by 2:20.*

## Karma · 2:20–2:50 · leave 10 seconds spare · Was the stall closed, or was the statement missing?

Codex caught a mistake in our design. A closed stall can genuinely have zero sales. A missing statement tells us nothing about sales that week. We changed the shared data contract so our model can distinguish those cases. We’d like one licensed lender to pilot the profile with consenting merchants. We’d time each review and ask merchants to explain their monthly payment in their own words.

*Q&A. Business bills affect affordability. Business-owned assets are reviewed separately as possible collateral. A second provider would need a statement importer and partner validation.*

## Two-minute Q&A

**Where would the data come from?** For the demo, synthetic statements and matching sale records. For a pilot, consenting merchants and a lender would agree a verified statement source and what counts as a business receipt.

**Could a personal transfer inflate the score?** Only matched business receipts enter scoring. An uncertain row is excluded. A claimed sale that conflicts with source evidence also goes to a reviewer. Some real cases will remain ambiguous.

**What about bills and collateral?** Business and utility bills inform the repayment budget. Evidence for an existing business asset goes to the lender separately. The cash-flow model uses trading activity; a claimed asset cannot raise its score.

**Why would a lender adopt it?** The hypothesis is that a consistent, dated summary saves time on small applications. Compare review time and decisions for the same cases with and without the profile. A second provider would need a statement adapter and partner validation.
