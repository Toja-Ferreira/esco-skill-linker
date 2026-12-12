# ESCOX baseline: status (12 Dec 2026)

Done end to end on test (primary) and dev (secondary). Full write-up: `docs/experiments/19_escox_results.md`.

## Headline (test, 6 courses, 108 lines; one blind Claude round)
| | lenient P@3 [95% CI] | strict P@3 |
|---|---|---|
| rerank (ours) | 0.574 [0.515, 0.667] | 0.235 |
| EC tool | 0.491 [0.418, 0.569] | 0.185 |
| ESCOX top 3, no threshold | 0.330 [0.260, 0.381] | 0.120 |
| rerank − ESCOX (paired) | +0.244 [0.189, 0.343], 6 of 6 courses | +0.114 [0.064, 0.202] |
| EC − ESCOX (paired) | +0.160 [0.083, 0.280], 5 of 6 courses | +0.065 [0.022, 0.121] |

Sources:
- the table: `results/escox_scores_test.csv`;
- dev, the same ordering: `results/escox_scores_dev.csv`;
- ESCOX as shipped, at its default 0.6, returns no skill on 78 of 108 test lines; at 0.8, none on 107 of 108: `results/escox_native_test.json`;
- this round agrees with the earlier one at kappa 0.847 on test (0.828 on dev), and its rerank and EC P@3 figures are within 0.04 of the earlier ones: `results/escox_agreement_test.json`.

## Commits (branch `escox-baseline`, from `e90409f`, the head of `course-lines`; all pushed)
- `5baf4b4`: the plan, committed before any scored run.
- `b4cbcb8`: the run code and ESCOX's raw outputs.
- `7a2e45e`: the plan's Deviations section (the threshold is 0.6, not 0.8).
- `11f4c95`: the tests (`docs/experiments/19_escox_tests.txt`: 14 OK) and the BibTeX.
- `2e7b961`: the test pool; `24184f0`: the test labels; `9aa846b`: the test results.
- `6ce12c9`: the dev pool; `ad26355`: the dev labels.
- The dev results, the results doc and this note are in the last commit (`git log -1`).

## BibTeX
Verified on Crossref: volume 25, July 2025, article 100772. Entry: `docs/experiments/escox.bib` (key `kavargyris2025escox`).

## Problems and decisions for you
- **The threshold.** The brief said ESCOX's default was 0.8; the code says 0.6. Both thresholds were run, and the deviation is recorded.
- **No CI.** The repository has no GitHub Actions, so the tests were run locally only.
- **One rater.** Gemini and human checks were not run; this is stated as a limitation.
- **Dev blinding.** On dev, one subagent listed its folder and saw the other slices' label-file names. It says it opened none. Test was clean.
- **Not computed:** our linker's P@1 on the 30 test lines where ESCOX returns a skill at 0.6. That would be the fairer native comparison, if you want it.
- **Pushing.** Pushing over SSH failed for this repository; https with gh's credentials worked.
- **Your call:** whether this goes into the paper, and whether to merge `escox-baseline`. No PR was opened.
