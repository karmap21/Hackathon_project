# VendorCredit screenshots for the deck

Phone-size (412 × 915 CSS px) captures of the shared merchant app, taken 28 Nov 2026. All data is synthetic sample data.

| File | What it shows | Demo link (append to the app URL) |
|---|---|---|
| `01-home-score.png` | Somchai's score card: 566 / 850, Fair · C, what's building it | `?persona=somchai` |
| `02-evidence-score-rises.png` | Adding rent payments: score bar 614, +48 | `?persona=somchai&tab=Evidence&add=rent` |
| `03-transfer-not-counted.png` | 182 business sales qualified; a personal transfer is **not counted** and the score stays at 566 | `?persona=somchai&tab=Evidence&add=transfer` |
| `04-score-report.png` | Score report after adding rent, water and a motorbike book: 656, Good · B | `?persona=somchai&tab=Profile&add=rent&add=water&add=motorbike` |
| `05-needs-attention.png` | Nok's water bill in the landlord's name: not counted, with how to fix it | `?persona=nok` |
| `06-new-user.png` | First run: "Add 2 more pieces of evidence to get your first score" | `?persona=new` |

Add `&still=1` to any link to turn off the count-up animation (used for these captures). Each link sets the state once per browser session; open it in a fresh tab to reset the demo.
