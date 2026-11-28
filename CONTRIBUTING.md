# How to add your work to VendorCredit

**You can merge your own module.** Push your changes to your feature branch, open a pull request (PR) with **base = `integration`**, check the changes, then merge it on GitHub. Karma merges `integration` into `main` when the combined demo works.

**Example:** Adi finishes the merchant screen on `adi/ui`. Adi pushes that branch, opens **`adi/ui` → `integration`**, tests the screen, and clicks **Merge pull request**. The rest of the team can then pull `integration` to try the screen. A push by itself only updates Adi's branch.

## Find your branch

| Person | Feature branch | What belongs there |
|---|---|---|
| Adi | `adi/ui` | Merchant and lender screens, interaction and layout |
| Rishabh | `rishabh/intake-review-policy` | Receipt classification, fraud review, bills, collateral and loan policy |
| Yash | `yash/scoring` | Business cash-flow features, score and explanations |
| Diya | `diya/fixtures-tests` | Seeded stores, synthetic evidence and regression tests |
| Karma | `karma/pipeline` | Backend integration, exports, shared dependencies and end-to-end checks |

If you've already pushed your work on a different branch, use that branch for your PR. Keep any unfinished files and commits where they are until you've checked what GitHub shows.

## Before the first push

1. Sign in to GitHub with the account Karma invited. Accept the invitation and open the [team repository](https://github.com/karmap21/Hackathon_project). Everyone who will push and merge needs write access. Karma can check this under **Settings → Collaborators**.
2. Check the repository's branch picker for `integration`. **If it's missing, Karma does this once:** select `main`, open the branch picker, type `integration`, then choose **Create branch: integration from main**.
3. Work in a clone of the shared repository. If your code is in a downloaded ZIP or a plain folder, keep that folder, clone into a **new** folder, switch to your feature branch there and copy your changed project files across. Preserve the clone's own `.git` directory.

## Option A · GitHub Desktop

1. **Get the repository.** Select **File → Clone repository → URL**, paste `https://github.com/karmap21/Hackathon_project.git`, choose a local folder and click **Clone**. If already cloned, select it under **Current repository**.
2. **Choose your branch.** Click **Fetch origin**. If your branch already exists, choose it under **Current branch**. For a new branch, switch to `integration`, click **Pull origin** if offered, then **Current branch → New branch**. Enter your branch name from the table and use `integration` as its starting point.
3. **Save and commit.** Open that clone in your editor. Save and test your work. Back in Desktop, inspect **Changes**, tick only the files you intend to share, write a short summary such as “Show repayment budget on merchant screen”, then click **Commit to [your branch]**.
4. **Publish.** Click **Publish branch** on your first push or **Push origin** thereafter. Follow the PR steps below. [GitHub Desktop guide to reviewing and committing changes](https://docs.github.com/en/desktop/making-changes-in-a-branch/committing-and-reviewing-changes-to-your-project-in-github-desktop)

## Option B · Terminal or VS Code

These commands use **Adi** as the example. Substitute your own branch and actual changed file paths. If the repo is already cloned, open a terminal inside that clone and skip the first two commands.

```sh
git clone https://github.com/karmap21/Hackathon_project.git
cd Hackathon_project
git remote -v
git fetch origin
```

For a **new feature branch**, start from the latest shared integration commit:

```sh
git switch -c adi/ui origin/integration
```

For an **existing feature branch**, use `git switch adi/ui`. If it exists only on GitHub, use `git switch --track origin/adi/ui`. Check `git status` for uncommitted changes before switching branches.

After editing and testing, run:

```sh
git status
git add -- app.py
git diff --cached
git commit -m "Show repayment budget on merchant screen"
git push -u origin adi/ui
```

Add other intended paths explicitly. The first push sets the upstream, so later pushes on that branch can use `git push`. Keep credentials, real statements and local environment files out of commits.

## Open and merge your own pull request

1. Open **[Pull requests](https://github.com/karmap21/Hackathon_project/pulls) → New pull request**. Set **base** to `integration` (destination) and **compare** to your feature branch (source). For Adi this must read **base: integration ← compare: adi/ui**.
2. Inspect **Files changed**. Check that the PR contains your intended changes. Create the PR with a title describing the result. In the description, include what changed, the command or scenario you tested, and the observed result. For a schema change, identify which teammate consumes it and agree the change with them.
3. When your test passes, conflicts are resolved and any checks or reviews GitHub requires have passed, click **Merge pull request → Confirm merge**, or the equivalent merge method enabled for the repo. Any further commits pushed to the same branch update that open PR. [GitHub guide to opening a PR](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/creating-a-pull-request) · [GitHub guide to merging](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/incorporating-changes-from-a-pull-request/merging-a-pull-request)
4. **Verify it landed.** The PR should say **Merged**. Switch the repository branch picker to `integration` and open your file. Share the PR link with the teammate who needs it.
5. For your next piece of work, fetch and branch from the updated `integration`, for example `git fetch origin` followed by `git switch -c adi/lender-screen origin/integration`. This also works if GitHub squash-merged your previous PR.

## When something goes wrong

| What you see | What to do |
|---|---|
| “Repository not found” or permission denied | Check the signed-in account in your browser **and** GitHub Desktop. For terminal Git, confirm `git remote -v` points to the team repository and authenticate with the invited account. Ask Karma to confirm write access if it persists. |
| “Nothing to compare” or an empty PR | Check the base and compare selectors. In your clone run `git status` and `git branch -vv`. Save, commit and push the intended files, then refresh the PR. |
| You started work on local `main` | Before pushing, run `git switch -c yourname/feature` in that clone using a fresh branch name. Your current local commits and edits come with you. Commit outstanding edits there and push that branch. Inspect the PR against `integration`. |
| “Push rejected” or “non-fast-forward” | On your feature branch, commit or safely set aside unfinished work. Run `git fetch origin`, then merge the remote copy of **your feature branch**, e.g. `git merge origin/adi/ui`. Resolve conflicts, test and push normally. Preserve teammates' commits. |
| GitHub reports merge conflicts with `integration` | On your feature branch, start with a clean `git status`. Run `git fetch origin` then `git merge origin/integration`. Open the listed files, reconcile both changes with the other author, remove conflict markers, stage the resolved paths, finish with `git commit` if prompted, test and push. Your existing PR updates. Use `git merge --abort` to cancel an in-progress merge and regroup. |
| Merge button is disabled | Read GitHub's message on the PR. Complete the specific check, request the required review, or ask Karma for write access. Recheck that the base is `integration`. |

**Release handoff.** Once the modules are together, Karma runs the merchant-offer and lender-review cases on the pitching laptop, opens **`integration` → `main`**, merges the tested revision and records the submission commit.
