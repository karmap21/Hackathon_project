# How we merge during the hackathon

**Everyone pushes their own branch. Karma merges small, tested pull requests into `main` throughout the day.** Everyone uses the UI and backend on `main` as the shared version.

## Each teammate

1. Start a new task from the latest `main`. In GitHub Desktop, switch to **main**, click **Fetch origin** and **Pull origin** if offered, then choose **Current branch → New branch**. Use a name like `yash/score-reasons`. If your current branch already has unfinished work, keep it and open the PR from there.
2. Commit and push whenever you want to save progress. When one change is usable, open a [pull request](https://github.com/karmap21/Hackathon_project/compare) with **base = main** and **compare = your branch**. Include what works, how you tested it, and anything another module needs. Use a draft PR for unfinished work. Further pushes update the same open PR.
3. Mark the PR ready and send Karma the link. If someone depends on the change, tell them when it lands. For the next task, make a fresh branch from updated `main`.

## Karma

- Check the [PR queue](https://github.com/karmap21/Hackathon_project/pulls) about every 20–30 minutes. Pick up a PR sooner if it unblocks another teammate. This is a suggested rhythm.
- Merge ready PRs one at a time. Read **Files changed**, check the author's test result and any checks GitHub requires. For a new interface, confirm the teammate consuming it can use the example output. Click **Merge pull request → Confirm merge**.
- Refresh your local `main` and smoke-test what just landed. For data and scoring, run `python -m unittest discover -s tests -v` in the project environment and check any skips. For UI or pipeline changes, also open `python -m streamlit run app.py` and try the affected merchant flow.
- Aim to freeze features at **16:45** for the **17:30** submission. Rehearse on one tested commit, record its SHA and take only fixes needed for the demo after that.

## Who owns what

| Person | Changes to send |
|---|---|
| Adi | Shared merchant UI, Home, Evidence and Profile |
| Rishabh | Business-only intake, classification, fraud review, bills, liabilities and collateral evidence |
| Yash | Score and explanations using eligible business data from Rishabh |
| Diya | Seeded merchants, evidence and regression tests |
| Karma | Backend wiring, exports, dependencies, merges and the demo build |

**Example.** Rishabh opens a PR that produces accepted shop sales. Once it lands, Yash can test the scorer on those rows. Adi can keep polishing the same UI in parallel. Karma wires the score into the merchant report, and Diya checks that adding a personal transfer leaves the business score unchanged.

## If your branch gets stuck

- **An existing PR targets `integration`.** Edit its base to `main` and reread **Files changed**. If it includes another feature you depend on, tell Karma which PR should land first.
- **GitHub reports a conflict.** On your feature branch, commit your current edits, fetch origin, then merge `origin/main` into your branch. Resolve the named files with their owner, test, and push. The existing PR updates automatically.
- **You edited local `main`.** Create a feature branch from your current work before pushing. The branch keeps your edits. Commit, push and open a PR.
- **Your files came from a ZIP.** Clone the repository into a fresh folder, create your branch there and copy over only your changed files. GitHub Desktop can then commit and push them.
