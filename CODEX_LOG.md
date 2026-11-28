# Codex contributions

| Stage | Lead | What the team asked | Change and evidence |
|---|---|---|---|
| Architecture | Karma | Define modules that five people can develop and merge independently | Defined one backend call for Adi's two screens, named the owner of each module and documented inputs and outputs in MASTER.md |
| Architecture review | Karma | Have subagents review the plan | Reviewers found that missing statements and quiet trading days could look identical. The data contract now carries explicit coverage dates. S03 and S06 test the difference |
| Pitch preparation | Karma | Create slides and assign each teammate a role | Created a five-slide deck with timed speaker notes. Checked the illustrative monthly payment and rendered each slide |
| Implementation | Diya | Build reproducible VendorCredit fixtures and check that personal inflows do not change the genuine-sales input | Generated eight demo shops and 500 separate training shops. Six fixture tests passed locally. The River Tea Shop check verified identical genuine sale rows across the clean, ordinary-transfer and contradicted-claim inputs. Downstream score and referral checks depend on pipeline integration. [PR #1](https://github.com/karmap21/Hackathon_project/pull/1) · [merge commit](https://github.com/karmap21/Hackathon_project/commit/b5381cda5322f06c1a844f5945c5bd92f27a48ac) |
| Integration check | Diya | Verify the same sales make it through intake even when mixed personal transfers are present | Seven fixture checks and two classification checks passed against the classifier on main. All three River statements yielded identical accepted sales. The ordinary transfer raised zero conflicts, the contradicted claim raised one, and a duplicate transaction ID was rejected. Score and offer outcomes still require the shared pipeline. [Classification checks](https://github.com/karmap21/Hackathon_project/commit/fc505f0ed442d6d253b39bbfd4698e29f3cc214a) |

During implementation, append the contributor, prompt intent, actual change, check performed and commit when available. Karma and Diya can record their Codex work here. Link supporting PRs before submission.
