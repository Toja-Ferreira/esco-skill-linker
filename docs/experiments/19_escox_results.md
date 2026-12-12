# Experiment 19 results: ESCOX as an external baseline on course lines

Plan: `docs/experiments/19_escox_plan.md`, committed `5baf4b4` before any scored run; its Deviations section is `7a2e45e`.
This is an exploratory offline baseline. It is not part of the teacher study's pre-registration.

Every number here comes from these committed files:
- `results/escox_scores_{test,dev}.csv`: P@1 and P@3 with 95% bootstrap CIs, paired differences and per-course figures.
- `results/escox_native_{test,dev}.json`: ESCOX's own output at its thresholds.
- `results/escox_agreement_{test,dev}.json`: this round compared with the earlier labelling round.

The labels are in `data/courses/escox/{test,dev}/labels.csv`, the raw ESCOX output in `data/courses/escox/{test,dev}_escox.json`.

**Systems:**
- **rerank:** our linker (`bm25 0.1, qwen3-4b`).
- **EC:** the EC ESCO Open Access Mapping tool, from its stored output (`tool`).
- **ESCOX:** `esco-skill-extractor` 0.1.18 with all-MiniLM-L6-v2. Its top 3 come from its own model's scores, with no threshold.

All three systems link to the same ESCO v1.2.1 skill URIs, and no URI was unmatched. Each system lists 3 skills on every line.

**Rater:** one new blind Claude round, run as 3 subagents per set on fixed slices. It used the experiment 18 prompt word for word and full ESCO definitions, and the raters never saw which system proposed a skill. The pools were 761 rows on test and 875 on dev. The CIs come from 2,000 resamples of the 6 courses (seed 42), and the differences are paired.

## Test set (primary: 6 courses, 108 lines)

| | lenient P@3 | strict P@3 | lenient P@1 | strict P@1 |
|---|---|---|---|---|
| rerank | 0.574 [0.515, 0.667] | 0.235 [0.168, 0.326] | 0.648 [0.556, 0.784] | 0.333 [0.224, 0.500] |
| EC | 0.491 [0.418, 0.569] | 0.185 [0.134, 0.232] | 0.556 [0.415, 0.702] | 0.306 [0.173, 0.476] |
| ESCOX | 0.330 [0.260, 0.381] | 0.120 [0.067, 0.157] | 0.426 [0.375, 0.494] | 0.231 [0.137, 0.313] |

Paired differences ("courses" = courses where the first system scores higher, of 6):

| | lenient P@3 | courses | strict P@3 | courses | lenient P@1 | strict P@1 |
|---|---|---|---|---|---|---|
| rerank − ESCOX | +0.244 [0.189, 0.343] | 6 | +0.114 [0.064, 0.202] | 6 | +0.222 [0.156, 0.329] | +0.102 [0.022, 0.212] |
| EC − ESCOX | +0.160 [0.083, 0.280] | 5 | +0.065 [0.022, 0.121] | 5 | +0.130 [0.016, 0.279] | +0.074 [0.000, 0.207] |
| rerank − EC | +0.083 [0.008, 0.173] | 4 | +0.049 [0.005, 0.135] | 5 | +0.093 [0.016, 0.169] | +0.028 [−0.030, 0.083] |

**Reading:**
- ESCOX's top 3 scores below both our linker and the EC tool on the primary metric. Both CIs exclude zero.
- ESCOX's strict P@3 is also below both systems'.
- For strict P@1, the EC − ESCOX interval touches zero (lower bound 0.000), so there is no clear difference there.
- Rerank − EC is a secondary contrast; the earlier round is the reference for that comparison.

## Dev set (secondary: 6 courses, 123 lines; our profiles were chosen on dev)

| | lenient P@3 | strict P@3 | lenient P@1 | strict P@1 |
|---|---|---|---|---|
| rerank | 0.696 [0.575, 0.777] | 0.355 [0.240, 0.447] | 0.805 [0.677, 0.904] | 0.480 [0.342, 0.591] |
| EC | 0.550 [0.491, 0.639] | 0.260 [0.189, 0.321] | 0.675 [0.603, 0.769] | 0.374 [0.286, 0.446] |
| ESCOX | 0.360 [0.292, 0.447] | 0.149 [0.092, 0.200] | 0.472 [0.347, 0.593] | 0.203 [0.134, 0.268] |

| | lenient P@3 | courses | strict P@3 | courses |
|---|---|---|---|---|
| rerank − ESCOX | +0.336 [0.205, 0.462] | 6 | +0.206 [0.119, 0.306] | 6 |
| EC − ESCOX | +0.190 [0.132, 0.258] | 6 | +0.111 [0.080, 0.135] | 6 |

Dev shows the same ordering as test. Because our profiles were chosen on dev, the rerank figures there are optimistic.

## ESCOX's own output (its thresholds)

| | test, 0.6 (default) | test, 0.8 | dev, 0.6 | dev, 0.8 |
|---|---|---|---|---|
| lines with no skill | 78 of 108 (72%) | 107 of 108 | 80 of 123 (65%) | 123 of 123 |
| skills per line, mean (max) | 0.31 (2) | 0.01 (1) | 0.39 (2) | 0 (0) |
| P@1 lenient where it returns one | 0.733 (n = 30) | 1.0 (n = 1) | 0.674 (n = 43) | n/a |
| P@1 strict where it returns one | 0.433 (n = 30) | 1.0 (n = 1) | 0.349 (n = 43) | n/a |

**What this shows:**
- **0.6:** used as shipped, ESCOX returns nothing for about two thirds of the course lines.
- **0.8:** it returns essentially nothing.
- **The P@1 rows:** these figures cover only the lines where ESCOX was confident. They are not comparable with the P@1 figures in the tables above, which cover every line. Our linker's P@1 on those same lines was not computed.

## This round against the earlier round (reported, not merged)

| | test | dev |
|---|---|---|
| rows labelled in both rounds | 584 | 696 |
| agreement, 3 verdicts (kappa) | 0.909 (0.847) | 0.888 (0.828) |
| agreement, lenient (kappa) | 0.942 (0.883) | 0.943 (0.883) |
| rerank lenient P@3, this round / earlier | 0.574 / 0.552 | 0.696 / 0.726 |
| EC lenient P@3, this round / earlier | 0.491 / 0.469 | 0.550 / 0.585 |
| rerank strict P@3, this round / earlier | 0.235 / 0.235 | 0.355 / 0.382 |
| EC strict P@3, this round / earlier | 0.185 / 0.191 | 0.260 / 0.301 |

**Round to round:**
- The new round's rerank and EC numbers are within 0.04 of the earlier round's.
- The gap between rerank and EC keeps its direction in both sets.
- On dev, the new round is slightly stricter.

## Limitations

- **Single rater, an LLM.** There is only one blind Claude round, run as 3 subagents. No Gemini round and no human check were done for this experiment. The earlier round's agreement figures (above) are the only consistency check.
- **Dev blinding.** On dev, one subagent listed its batch folder and saw the other slices' output file names. It reported that it opened none of them.
- **ESCOX was built for job ads.** It is designed for job postings and CVs, not course pages. Course lines are short and often bare headings, which suits a dense ranker less than its intended input.
- **Small model.** ESCOX uses all-MiniLM-L6-v2, an English-only model, and it splits lines on punctuation and on the letter sequences "and" and "or", even inside words.
- **Top 3 versus threshold.** The primary comparison uses ESCOX's top 3 with its threshold ignored. This favours ESCOX: as shipped it would return no skill for most lines.
- **ESCO version.** ESCOX ships 13,939 skills. Their URIs equal the v1.2.1 skills used here, but the bundled labels and descriptions were not compared text by text.
- **Small test set.** There are 6 courses and 108 lines from one university, so the CIs are wide.

## Plain findings

- On course lines, ESCOX's top 3 is clearly worse than both our linker and the EC tool: on test, lenient P@3 is 0.330, against 0.574 and 0.491.
- As shipped, ESCOX at its default threshold of 0.6 returns no skill for 72% of the test lines.
- No result in this experiment favours ESCOX, except that its few above-threshold picks score a high P@1 on that selected subset.
