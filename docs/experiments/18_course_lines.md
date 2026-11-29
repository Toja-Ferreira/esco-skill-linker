# Experiment 18: course lines, the linker against the EC's ESCO Open Access Mapping tool

Branch `course-lines`. Code: `experiments/18_course_lines.py`. Working report, with every
intermediate step: `data/courses/eval/REPORT.md`. The development results below come from
lines that were also used to diagnose problems, choose the configurations and score them. The
final test on new pages, pre-registered in [18_final_test_plan.md](18_final_test_plan.md), is
reported in "Final test (new course pages)" at the end.

## Question

Course pages describe what students learn one line at a time: learning outcomes, contents
lists, assessment notes. The European Commission's ESCO Open Access Mapping tool links such
lines to ESCO concepts. The question: **can the linker, which was built and tuned on occupation
descriptions, match or beat the tool on single course lines, and with which configuration?** A
second condition: whatever is chosen must not lose on the repository's occupation benchmark.

## Development set

- **6 public University of Aveiro course pages in English:** industrial electronics, maths and
  statistics, molecular and cell biology labs, plurilingual and intercultural education,
  programming fundamentals, tourism economics. The texts are in `data/courses/text/`.
- **123 lines.** The tool splits each page into lines itself and marks some lines as noise. The
  123 lines it keeps are the units scored. Its top 5 per line are stored in
  `data/courses/esco-tool/`, run in English with Top K 15.
- **The same 123 lines were also used for diagnosis** (Phase 0,
  [`experiments/18_phase0/`](../../experiments/18_phase0/)) before the configurations were
  chosen. Nothing here is held out.
- Each system's top 3 per line is labelled right / borderline / wrong for that line. All
  labelled rows are in `data/courses/2026-11-26_course_lines_eval.csv`: 1,713 distinct
  (line, concept) rows.

## Phase 0: what the diagnosis found

The original scratch diagnostics are in [`experiments/18_phase0/`](../../experiments/18_phase0/):
- `diag.py` and its output `diag.csv`: every scored line, both systems' top 3 with both raters'
  verdicts, and each item's rank in our runs;
- `probe2.py`: a first probe of name-level fusion.

They were copied unchanged and not rerun, most likely against 79c5583 (see that folder's
README). Each finding below can be checked against `diag.csv` directly. The pool results that
confirm it are listed with it.

1. **Skill groups.** The tool often returns ESCO skill groups and fields ("travel, tourism and
   leisure", "programming", "languages") rather than skills. In `diag.csv`, 22 of the tool's 359
   top-3 items resolve to no English ESCO skill. The esco-course-agent audit counts the same 22
   (`results/2026-11-26_comparison_audit.md` in that repository). So the primary metric
   **excludes skill groups**: the tool's top 3 is its first 3 distinct non-group concepts from
   its top 5, and our variants run with the groups flag off. Every result is also reported with
   groups.
2. **The problem is ordering, not recall.** Most of the tool's good items are already near the
   top of our fused ranking, just not in its top 3. These are its items labelled right or
   borderline that resolve to an ESCO skill (`diag.csv`):

   | labels | such items | in our fused top 50 | in our top 10 | median rank |
   |---|---:|---:|---:|---:|
   | Gemini (original) | 167 | 158 | 116 | 4 |
   | Claude (original) | 216 | 198 | 142 | 4 |

   The pool confirms it. Qwen3-Reranker-4B over a first stage's top 50 adds +0.230 to +0.252
   lenient P@3 to that first stage, whichever of the 10 BM25/cleaning first stages it is
   (Claude labels; +0.165 to +0.187 with Gemini's). All CPU variants (no reranker) span
   only 0.469 to 0.531 (0.420 to 0.488) (`results/course_lines_scores.csv`,
   `results/course_lines_scores_gemini-uniform.csv`).
3. **Hidden labels don't matter here.** Of the tool's labels, 251 matched an ESCO alternative
   label and 85 a preferred label. Only 1 matched a hidden label, and both raters called it wrong
   (`diag.csv`, column `match`). On occupations, adding hidden labels to the skill documents
   changes nothing measurable: English hybrid nDCG@10 is 0.3794 with or without them in BM25,
   and 0.3793 with them in both runs (`results/hidden_labels.md`, experiment 17, not adopted).
   The course-line variants therefore leave the documents as they are.

**What still can't be checked:** `probe2.py`'s printed scores were not saved. Rerunning it needs
two scratch inputs that are not committed: a 312 MB label-embedding file and its label table.
Its result was superseded by the name-level fusion family in the pool. Both diagnostics used
the original mixed labels (`gemini-orig`, `claude-orig`), not the uniform relabel.

## Method: a fixed pool and a fixed selection rule

**Pool.** One fixed set of 140 variants, each run on all 123 lines, keeping each variant's top
3 (`data/courses/eval/variants_top3.json`):
- BM25 weight 0.0–0.4 in the hybrid;
- line cleaning (numbering, bullets and cross-references stripped) on and off;
- two other EmbeddingGemma prompt formats;
- name-level fusion: a third run scoring each skill by its best-matching single label, over a
  grid of BM25 weight × name weight;
- Qwen3-Reranker-0.6B and Qwen3-Reranker-4B over the top 50 of each BM25/cleaning first stage;
- all of the above again with skill groups on;
- the tool, with and without groups.

The union of all top 3s is the 1,713 rows. 608 come from the earlier tool-vs-linker comparison
and 1,105 are new. Every variant is fully labelled.

**Metric.** P@1 and P@3, strict (right only) and lenient (right or borderline), over the 123
lines. Intervals are 95% percentile bootstrap over the 6 courses (2,000 draws, seed 42),
paired. "Courses won" counts the courses on which a variant's P@3 is higher than the current
linker's. **Primary: lenient P@3, skill groups excluded, Claude labels.**

**Selection rule** (`select` in `experiments/18_course_lines.py`, written before any new label
existed):
1. A variant must beat the current linker on the primary metric, and so must at least one of
   its grid neighbours.
2. It must beat the current linker on at least 2/3 of the courses.
3. The best score wins. Among variants within 0.01 of it, the simplest or cheapest wins.

The rule is applied twice: to CPU variants (no reranker) and to all variants. Leave one course
out (LOCO) applies the rule on 5 courses and scores its pick on the sixth.

**Regression check.** Every candidate also runs on the occupation benchmark: test split, 608
English descriptions, nDCG@10 against the current linker with a paired 95% interval over
occupations. A candidate passes if that interval includes zero or is above it.

## Labelling history

The labels changed four times. Each change is kept as its own column of the evaluation set.

| step | rows | who | what they saw | column |
|---|---:|---|---|---|
| 1. original comparison | 608 | Gemini web ("Auto"; prompt in `data/courses/labels/GEMINI_PROMPT_original.md`); Claude | line cut to 220–240 characters and definition cut to 90–110 for Claude; full text for Gemini | `gemini-orig`, `claude-orig` |
| 2. overnight, new rows | 1,105 | 4 fresh Claude subagents, blind batches | full line and definition, clarified rule | `claude-new-overnight` |
| 3. uniform relabel | 1,713 | 6 fresh blind Claude subagents | opaque ids, course, line, skill, full definition, one prompt (`data/courses/eval/PROMPT_claude.md`) | `claude-uniform` (primary) |
| 4. Gemini web | 1,713 | Gemini web, model "Auto" | the same fields and rule (`data/courses/eval/gemini_web/GEMINI_PROMPT.md`) | `gemini-uniform` (secondary) |

Source: the "Labelling conditions" table in `data/courses/eval/REPORT.md`.

- **Mixed halves (steps 1 and 2) were a problem.** Systems map to the two halves very unevenly.
  The current linker's top 3 is entirely in the original 608 rows; the 4B profile has 205 of its
  369 items in the new rows. So the condition difference between halves fed straight into the
  comparison (`data/courses/eval/conditions_uniform.out`). That is why every row was relabelled
  under one condition.
- **How the uniform labels compare** with the earlier ones, before the teacher decision
  (`data/courses/eval/conditions_uniform.out`):

  | comparison | rows | agreement | kappa | right/borderline share |
  |---|---:|---:|---:|---|
  | `claude-orig` vs `claude-uniform` | 608 | 0.83 | 0.73 | 0.535 → 0.503 |
  | `claude-new-overnight` vs `claude-uniform` | 1,105 | 0.88 | 0.78 | 0.417 → 0.446 |

- **The teacher-training decision.** The rule calls "teach X" skills wrong unless the course
  trains teachers. You decided that plurilingual and intercultural education trains teachers
  and no other course does. Its 25 teach rows were relabelled by one more blind subagent told
  "This course trains teachers", and 12 changed. Gemini got the same decision in its prompt.
  (`data/courses/eval/claude_uniform/teach_01.labels.csv`; REPORT.md, "The teacher-training
  decision".)
- **Gemini web, model "Auto".** The fixed models were locked on the account, so the model
  behind each of the 9 chats is unknown and may differ between chats. The prompt was pasted as
  text and each chunk attached as a file, because the input box cuts pasted text at about
  32,000 characters. All 9 answers passed the format check on the first try
  (`data/courses/eval/gemini_web/out/LOG.md`, `MODEL.txt`).
- **Gemini drift** against its own original labels on the 608 rows
  (`results/course_lines_gemini_drift.json`): agreement 0.71 (kappa 0.51) on three verdicts,
  0.82 (kappa 0.65) lenient. This run is more lenient: the right/borderline share went from
  0.42 to 0.48. Model, prompt and fields all changed, so this measures drift of the conditions,
  not of one model. **Don't compare the new Gemini labels with the esco-course-agent
  repository's original Gemini numbers.**

**Original Gemini prompt against `GEMINI_PROMPT.md`.** The prompt used for the original 608
Gemini labels (26 Nov, Gemini web, "Auto") is saved verbatim in
`data/courses/labels/GEMINI_PROMPT_original.md`. Both runs were Gemini web on "Auto", so the
model setting was the same, but Auto may have routed to different models. What differs, as
possible explanations of the 0.71 drift:

| | original (`gemini-orig`) | uniform (`gemini-uniform`, `GEMINI_PROMPT.md`) | likely effect |
|---|---|---|---|
| right | "the line covers it (for activities: students are shown doing it)" | the same, plus "for knowledge items; a line that only names the topic counts" | more right on topic-name lines; fits the higher lenient share (0.42 → 0.48) |
| borderline | "the topic is named or only partly covered" | adds "the topic is named but the activity is not shown" and "the skill is too generic to be sure" | generic skills move from wrong (or right) to borderline |
| wrong | "another sense ("Ohm's Law" → canon law), or not supported" | the same, plus "teach X / educate on X / provide training in X" wrong unless the course trains teachers, with the course decision (plurilingual education trains teachers) | teach rows change in both directions |
| how to judge | the question only: "does the line shown support this skill?" | "Use the definition to understand what the skill means; then judge only whether the line supports it", and "Judge each row on its own, using only the line shown" | the definition is used for meaning, not as evidence |
| fields shown | the original blind sheet: course, row number, skill, ESCO definition (placeholder "(not an English ESCO skill label)" on 22 rows), skill URI, reuse level | opaque id, course, line, skill, full definition ("(no ESCO description)" on 100 rows); no row number, URI or reuse level | the URI and reuse level are extra cues; reuse level may have signalled how generic a skill is |
| batch | the 608-row blind sheet, shuffled, labelled in about 15 minutes; the number of chats isn't recorded | 1,713 shuffled rows in 9 chats (prompt pasted, chunk attached) | different rows around each row |

Only the rule wording and the fields are documented. The model routing behind "Auto" is unknown
for both runs, so the drift can't be split between these causes.


## Results (dev)

**Headline, both raters side by side.** Lenient P@3, skill groups excluded, teacher decision
applied. Sources: `results/course_lines_scores.csv`,
`results/course_lines_scores_gemini-uniform.csv`, `results/course_lines_selection.json`,
`results/course_lines_selection_gemini-uniform.json`. `rescore` prints the table
(`data/courses/eval/rescore.out`).

| | P@3 Claude | P@3 Gemini | − current, Claude | − current, Gemini | courses won, Claude / Gemini | − tool, Claude | − tool, Gemini |
|---|---:|---:|---|---|---|---|---|
| current (default) | 0.472 | 0.444 | | | | −0.114 [−0.174, −0.053] | −0.100 [−0.124, −0.075] |
| tool | 0.585 | 0.545 | +0.114 [+0.053, +0.174] | +0.100 [+0.075, +0.124] | 5 / 6 | | |
| `course_lines` (BM25 0.2, names 0.4) | 0.531 | 0.488 | +0.060 [+0.017, +0.098] | +0.043 [+0.012, +0.071] | 5 / 4 | −0.054 [−0.141, +0.015] | −0.057 [−0.111, −0.011] |
| previous `course_lines` (BM25 0.2, names 0.2) | 0.515 | 0.472 | +0.043 [+0.010, +0.073] | +0.027 [+0.000, +0.056] | 4 / 4 | −0.070 [−0.146, −0.003] | −0.073 [−0.115, −0.026] |
| `course_lines_rerank` (BM25 0.1, Qwen3-4B) | 0.726 | 0.626 | +0.255 [+0.167, +0.347] | +0.182 [+0.127, +0.224] | 6 / 6 | +0.141 [+0.040, +0.232] | +0.081 [+0.027, +0.120] |

Leave one course out, the rule's pick per fold, − current / − tool:

| | Claude | Gemini |
|---|---|---|
| CPU rule | +0.039 / −0.078 (picks names 0.4 on 5 of 6 folds) | +0.013 / −0.085 (picks names 0.4 on 2 of 6 folds) |
| overall rule | +0.240 / +0.123 (picks BM25 0.1 or 0.0, cleaned, with Qwen3-4B) | +0.161 / +0.064 (picks Qwen3-4B over BM25 0.0–0.4) |

- **Both raters rank the systems the same way:** current < previous CPU profile < CPU profile <
  tool < 4B profile. Gemini's numbers are lower across the board.
- **Strict P@3 of the 4B profile:** 0.382 with Claude labels, 0.306 with Gemini labels.
- **With skill groups on** (each variant's own groups run; the tool as shown): the tool scores
  0.627 (Claude) / 0.577 (Gemini) and the 4B profile 0.775 / 0.694. That is +0.148
  [+0.004, +0.276] / +0.117 [+0.026, +0.199] over the tool. The CPU profile scores 0.534 / 0.485.
- **Overall pick under Gemini** is BM25 0.2 with Qwen3-4B rather than 0.1. It is level on
  occupations (below). The profile stays at 0.1, Claude's pick.

**By course** (lenient P@3, Claude / Gemini; `P@3 per course` in the same two score files):

| | industrial electronics | maths and statistics | molecular and cell biology | plurilingual education | programming | tourism economics |
|---|---|---|---|---|---|---|
| current | 0.56 / 0.44 | 0.32 / 0.35 | 0.56 / 0.46 | 0.73 / 0.62 | 0.47 / 0.51 | 0.27 / 0.32 |
| tool | 0.56 / 0.54 | 0.49 / 0.49 | 0.59 / 0.54 | 0.89 / 0.67 | 0.60 / 0.60 | 0.47 / 0.45 |
| `course_lines` | 0.63 / 0.53 | 0.30 / 0.35 | 0.57 / 0.48 | 0.82 / 0.69 | 0.60 / 0.59 | 0.32 / 0.32 |
| `course_lines_rerank` | 0.74 / 0.68 | 0.75 / 0.59 | 0.87 / 0.67 | 0.82 / 0.69 | 0.79 / 0.71 | 0.42 / 0.42 |

The 4B profile beats the tool on 4 of 6 courses under Claude's labels and 5 of 6 under Gemini's.
Tourism economics goes to the tool under both: 0.42 against 0.47 (Claude) and 0.45 (Gemini).
Plurilingual education goes to the tool under Claude's labels (0.82 against 0.89), where the
teacher decision makes the tool's "teach languages"-type items count.

**The CPU profile switch.** The rule for it was fixed before the Gemini labels and the human
check (REPORT.md, "Decision rule for the CPU profile"): switch to BM25 0.2, names 0.4 only if
it is the rule's pick under both raters, it passes the occupation benchmark, and the human check
doesn't contradict it. All three held, so `PROFILES["course_lines"]` in `src/linker.py` changed
from names 0.2 to names 0.4.

## Human check

60 rows labelled by you, blind (`data/courses/eval/human_check.csv`). Categories and sources
are in `data/courses/eval/human_check.answers.json`; results are in
`data/courses/eval/human_agree.out`. The rows were sampled with the earlier mixed labels:
- 30 rows where the 4B profile and the tool disagree, 5 per course;
- 10 of the 4B profile's rank-1 items that the current linker lacks;
- 10 one-sided items Claude labelled wrong, 5 from each side;
- 10 random rows.

| you against | all 60: agreement / kappa | lenient: agreement / kappa | 30 disagreement rows: agreement |
|---|---|---|---|
| `claude-uniform` (primary) | 0.77 / 0.65 | 0.85 / 0.64 | 0.83 |
| `gemini-uniform` | 0.62 / 0.43 | 0.77 / 0.50 | 0.53 |
| `claude-mixed` | 0.77 / 0.65 | 0.83 / 0.59 | 0.83 |

**Corrected 4B-vs-tool gap** (lenient P@3, from `human_agree.out`). The gap counts only items
one system has and the other doesn't. Your verdicts on the sampled one-sided rows rescale
Claude's:

| | gap |
|---|---:|
| with `claude-uniform` labels | +0.141 |
| Claude's right/borderline one-sided items, scaled by how often you confirm them | +0.170 |
| ... plus Claude's wrong one-sided items you would call right/borderline | +0.209 |

You confirmed Claude's right/borderline items at 1.00 for the 4B profile (n=16) and 0.91 for
the tool (n=11). You called Claude's "wrong" items right or borderline at 0.43 (n=7) and 0.17
(n=6). **These corrections are coarse:** each rate rests on 6 to 16 rows, one changed verdict
moves a rate by 0.06 to 0.17, and the corrected gaps carry no interval. They say the human check
doesn't shrink the gap. They don't measure it.

## Occupation benchmark (regression check)

Test split, 608 English descriptions. The current linker reproduces `results/fusion_test.csv`
to 6 decimals. Source: `results/course_lines_bench_test.csv` and the per-variant files in
`results/course_lines_bench/`. The rows marked † are computed from those per-variant files
with the same bootstrap as `bench` (seed 42, 2,000 draws); they are not in the summary file.

| variant | nDCG@10 | − current [95% CI] | verdict |
|---|---:|---|---|
| current | 0.3794 | | |
| `course_lines` (BM25 0.2, names 0.4) | 0.3755 | −0.004 [−0.010, +0.002] | passes |
| previous `course_lines` (BM25 0.2, names 0.2) † | | −0.002 [−0.007, +0.002] | passes |
| BM25 0.1, names 0.4 (the CPU rule's dev-only pick before the uniform labels) † | | −0.011 [−0.018, −0.004] | fails |
| BM25 0.2 | 0.3725 | −0.007 [−0.011, −0.003] | fails |
| BM25 0.3, cleaned | 0.3777 | −0.002 [−0.004, +0.001] | passes |
| prompt title | 0.3751 | −0.004 [−0.007, −0.002] | fails |
| BM25 0.0, Qwen3-0.6B † | | −0.030 [−0.041, −0.018] | fails |
| `course_lines_rerank` (BM25 0.1, Qwen3-4B) | 0.4083 | +0.029 [+0.018, +0.040] | passes, improves |
| BM25 0.2, Qwen3-4B (Gemini's overall pick) | 0.4098 | +0.030 [+0.020, +0.042] | passes, improves |

## Costs

From one timing run on all 123 lines (`data/courses/eval/NIGHT_LOG.md`, 10:05) and the pool's
reranker runs (same file, 02:02). None of this is in `results/`.

| | GPU, per line | CPU, per line | memory |
|---|---:|---:|---|
| default | 59 ms | 153 ms | as before |
| `course_lines` | 75 ms | 156 ms | + 312 MB for the name-level label index (101,488 vectors × 768, float32) |
| `course_lines_rerank` | 1.50 s | not measured | 7.58 GiB GPU for Qwen3-Reranker-4B |

The `course_lines` timing was measured with names 0.2. Names 0.4 uses the same index and does
the same work. The 4B reranker runs on a CPU only when asked explicitly
(`src/retrieval/rerank.py`, `resolve_device`), at roughly 3 pairs per second. REPORT.md's
estimate is about 15–20 s per line, not measured.

## Not adopted, and why

| variant | dev result (lenient P@3, Claude / Gemini) | why not |
|---|---|---|
| line cleaning | BM25 0.2 cleaned 0.491 / 0.455 against 0.485 / 0.463 uncleaned | no consistent gain |
| other EmbeddingGemma prompts | title 0.455 / 0.428, sts 0.436 / 0.407, against the current 0.472 / 0.444 | worse; sts significantly (−0.035 [−0.055, −0.011] under Claude) |
| lower BM25 weight alone | BM25 0.2: 0.485 / 0.463 | small gain, interval includes zero, and it fails the occupation benchmark (−0.007) |
| BM25 0.1, names 0.4 | 0.528 / 0.480 | fails the occupation benchmark (−0.011) |
| Qwen3-Reranker-0.6B | BM25 0.0: 0.577 / 0.515, level with the tool | far below the 4B model; fails the occupation benchmark (−0.030) |
| skill groups on | 4B with groups 0.775 / 0.694 | groups are not skills; the profiles leave them off, and the metric excludes them |

All dev numbers are from `results/course_lines_scores.csv` and
`results/course_lines_scores_gemini-uniform.csv`; occupation numbers are from the previous
table. **Not tested:** name-level fusion combined with a reranker, and bge-reranker-v2-m3.

## Limitations

- **Development results only.** The 123 lines were used for diagnosis, for selection and for
  scoring. The final test on new pages, below, decides.
- **6 courses, one university, English only.** The intervals resample 6 courses, so they are
  rough. The profiles refuse other languages.
- **LLM labels.** The primary rater, Claude, is the same model family that wrote this code.
  An LLM reranker may also favour what LLM raters like. Gemini and the human check speak against
  a large effect of this, but they don't rule it out.
- **The Gemini run is not one known model.** "Auto" may have routed chats differently. It
  drifts from the original Gemini labels (0.71), and it agrees less with you than Claude does
  (0.62 against 0.77).
- **The human check is small and was not sampled for every question.** It can't confirm the
  CPU profile's 0.016 gain over names 0.2.
- **The tool's top 3 without groups is a choice:** its first 3 distinct non-group concepts from
  its top 5. The earlier audit counted the tool's groups as wrong instead.
- **The 4B profile is not bit-exact against the experiment.** Its fp16 scores depend on
  batching, which swaps near-ties on 6 of 123 lines (`tests/test_linker.py`).
- **The CPU decision hinges on a small difference.** The rule picks names 0.4 on only 2 of 6
  Gemini LOCO folds.

## Final test (new course pages)

The [pre-registered plan](18_final_test_plan.md) was run once, on 27–28 Nov 2026, and nothing was tuned on the
test pages.
- **Systems:** the four systems frozen at commit `35512d0`.
- **Pages:** six new University of Aveiro course units from at least five departments or schools,
  none from a dev area. They give 108 lines the EC tool keeps (`data/courses/test/SELECTION.md`,
  `data/courses/test/esco-tool/LOG.md`).
- **Labels:** every one of the 829 pooled (line, skill) rows has a label from fresh blind Claude
  subagents (primary) and from Gemini web (secondary). You also labelled a 60-row human check, drawn
  as on dev.
- **Metric:** lenient P@3 with skill groups excluded, intervals from 2,000 paired draws over the
  courses (seed 42).

Sources:
- `results/course_lines_test_scores.csv`, written by `python -m experiments.18_final_test score`
  with dev's scoring code;
- `data/courses/test/eval/human_agree.out`;
- `data/courses/test/eval/gemini_web/out/LOG.md`.

### The three pre-registered claims

The plan's rule: a claim holds if the difference is positive with a 95% CI that excludes zero under
Claude's labels, **and** positive (point estimate) under Gemini's. Otherwise it is not supported.
"Loses to" needs the mirror: negative with a CI that excludes zero under Claude, and negative under
Gemini.

| claim | Claude [95% CI] | Gemini | verdict |
|---|---|---|---|
| the 4B profile beats the tool | +0.083 [+0.005, +0.163] | +0.040 | **holds** |
| the CPU profile beats the current linker | +0.025 [−0.002, +0.071] | +0.059 | **not supported:** Claude's CI includes zero |
| the CPU profile beats the tool | −0.065 [−0.147, +0.021] | −0.040 | **not supported.** "Loses to" is not supported either: Claude's CI includes zero. |

**On new pages, `course_lines_rerank` beats the EC tool, and `course_lines` shows no measurable gain
over the current linker.**

### Every system, both raters

Lenient P@3, skill groups excluded. "Courses won" counts the courses where the system's P@3 is
higher, out of six.

| | P@3 Claude | P@3 Gemini | P@1 Claude / Gemini | − current, Claude | − current, Gemini | − tool, Claude | − tool, Gemini | courses won against current / tool, Claude | the same, Gemini |
|---|---:|---:|---|---|---|---|---|---|---|
| current (default) | 0.380 | 0.469 | 0.509 / 0.565 |  |  | −0.090 [−0.193, −0.013] | −0.099 [−0.207, −0.014] | – / 2 | – / 1 |
| tool | 0.469 | 0.568 | 0.565 / 0.602 | +0.090 [+0.013, +0.193] | +0.099 [+0.014, +0.207] |  |  | 3 / – | 4 / – |
| `course_lines` (BM25 0.2, names 0.4) | 0.404 | 0.528 | 0.537 / 0.602 | +0.025 [−0.002, +0.071] | +0.059 [−0.010, +0.154] | −0.065 [−0.147, +0.021] | −0.040 [−0.104, +0.044] | 5 / 2 | 5 / 2 |
| `course_lines_rerank` (BM25 0.1, Qwen3-4B) | 0.552 | 0.608 | 0.657 / 0.648 | +0.173 [+0.120, +0.279] | +0.139 [+0.067, +0.268] | +0.083 [+0.005, +0.163] | +0.040 [−0.033, +0.107] | 6 / 5 | 6 / 4 |

**By course** (lenient P@3, Claude / Gemini; `P@3 per course` in the score file):

| | Fundamentos do Design | Legislação e Administração Urbanística | Química de Materiais Agro-Florestais | Metodologias de Avaliação em Fisioterapia | História da Arquitetura | Energia nos Edifícios |
|---|---|---|---|---|---|---|
| current | 0.37 / 0.59 | 0.33 / 0.35 | 0.43 / 0.50 | 0.42 / 0.45 | 0.27 / 0.36 | 0.38 / 0.54 |
| tool | 0.33 / 0.63 | 0.60 / 0.62 | 0.41 / 0.50 | 0.52 / 0.56 | 0.58 / 0.67 | 0.38 / 0.52 |
| `course_lines` | 0.48 / 0.78 | 0.38 / 0.50 | 0.45 / 0.64 | 0.44 / 0.48 | 0.36 / 0.48 | 0.36 / 0.47 |
| `course_lines_rerank` | 0.48 / 0.74 | 0.52 / 0.62 | 0.59 / 0.59 | 0.54 / 0.48 | 0.79 / 0.79 | 0.49 / 0.62 |

- **The 4B profile beats the tool on five of six courses under Claude and four under Gemini.**
  - Under Claude, Legislação goes to the tool: 0.52 against 0.60.
  - Under Gemini, Legislação is a tie at 0.62, and Fisioterapia goes to the tool: 0.48 against 0.56.
- **The 4B profile beats the current linker on all six courses under both raters.**
- **The CPU profile beats the current linker on five of six courses under each rater, but by
  little.** Under Claude, its largest gain is Fundamentos do Design: 0.48 against 0.37. It loses
  Energia nos Edifícios: 0.36 against 0.38.

### Human check

60 rows, labelled by you, blind (`data/courses/test/eval/human_check.csv`). They were drawn as on
dev, from the test Claude labels:
- 30 rows where the 4B profile and the tool disagree;
- 10 of the 4B profile's rank-1 items that the current linker lacks;
- 10 one-sided items Claude labelled wrong;
- 10 random rows.

On test there is one Claude condition, so `claude-mixed` in `human_agree.out` is the same column as
`claude-uniform`.

| you against | all 60, three verdicts: agreement / kappa | all 60, lenient: agreement / kappa | lenient agreement: disagreement rows | 4B rank 1 | Claude-wrong | random |
|---|---|---|---|---|---|---|
| `claude-uniform` (primary) | 0.58 / 0.36 | 0.80 / 0.49 | 1.00 | 0.70 | 0.50 | 0.60 |
| `gemini-uniform` | 0.58 / 0.35 | 0.82 / 0.52 | 0.93 | 0.70 | 0.60 | 0.80 |

On the 30 disagreement rows, every verdict from you and from Claude was right or borderline. So
lenient agreement is complete there, and kappa is undefined.

**Corrected 4B-vs-tool gap** (lenient P@3, as on dev). The gap counts only items one system has and
the other doesn't. Your verdicts on the sampled one-sided rows rescale Claude's:

| | gap |
|---|---:|
| with `claude-uniform` labels | +0.083 |
| Claude's right/borderline one-sided items, scaled by how often you confirm them | +0.083 |
| ... plus Claude's wrong one-sided items you would call right/borderline | +0.124 |

You confirmed Claude's right/borderline items at 1.00 for the 4B profile (n=18) and 1.00 for the
tool (n=12). You called Claude's "wrong" items right or borderline at 0.60 (n=5) and 0.40 (n=5). As
on dev, these corrections are coarse and carry no interval. The last row rests on 5 rows per side.
They say the human check doesn't shrink the gap; they don't measure it.

### Secondary results (reported, deciding nothing)

- **Skill groups on:** each system's own groups run; for the tool, its groups as shown.
  - The 4B profile against the tool: +0.116 [+0.048, +0.194] under Claude, +0.062 [−0.022, +0.146]
    under Gemini.
  - The CPU profile against the current linker: +0.028 [+0.005, +0.071] under Claude, +0.062
    [−0.002, +0.154] under Gemini.
- **Strict P@3** (only "right" counts):
  - The 4B profile scores 0.235 under Claude and 0.160 under Gemini. The tool scores 0.191 and
    0.182.
  - The 4B profile against the tool: +0.043 [+0.005, +0.117] under Claude, and **−0.022 [−0.095,
    +0.084] under Gemini, a negative point estimate.**
- **Gemini's own interval on the 4B profile against the tool includes zero:** +0.040 [−0.033,
  +0.107]. The plan asks Gemini for a positive point estimate only, which holds. The interval is
  reported here, not used.
- **The tool against the current linker:** +0.090 [+0.013, +0.193] under Claude, +0.099 [+0.014,
  +0.207] under Gemini.

### Dev against test

| lenient P@3 | dev | test |
|---|---|---|
| 4B profile − tool, Claude | +0.141 [+0.040, +0.232] | +0.083 [+0.005, +0.163] |
| 4B profile − tool, Gemini | +0.081 [+0.027, +0.120] | +0.040 [−0.033, +0.107] |
| CPU profile − current, Claude | +0.060 [+0.017, +0.098] | +0.025 [−0.002, +0.071] |
| CPU profile − tool, Claude | −0.054 [−0.141, +0.015] | −0.065 [−0.147, +0.021] |
| 4B profile, Claude | 0.726 | 0.552 |
| tool, Claude | 0.585 | 0.469 |
| current, Claude | 0.472 | 0.380 |

**The 4B-vs-tool gap shrinks from +0.141 on dev to +0.083 on test** (−0.058). That is the expected
cost of choosing on dev, and the gap stays positive. The CPU profile's dev gain over the current
linker (+0.060) does not carry over. Every system scores lower on the test pages than on dev, the
tool included.

### Limitations of the final test

- **6 courses on each side.** Dev and test each have six courses, from one university, in English.
  The intervals resample six courses, so they are rough. The 4B claim's lower bound, +0.005, only
  just clears zero.
- **LLM raters are primary.** Claude, the primary rater, is the same model family that wrote this
  code, and an LLM reranker may favour what LLM raters like. Gemini and the 60-row human check agree
  on the direction of the 4B claim, but the human check is small. Your lenient agreement with Claude
  is 0.80 (kappa 0.49).
- **Gemini is "Auto".** The Gemini web run used "Auto", the setting on dev, so it is not one known
  model (`data/courses/test/eval/gemini_web/out/MODEL.txt`).
- **The EC tool's version differs.** The tool was v1.3.1 on test and v1.3.0 on dev. On the dev texts
  rerun on v1.3.1, 102 of 102 compared lines had the same top 3. Tourism economics timed out on
  v1.3.1, so it isn't among them.
- **The 4B profile is slow and needs a GPU.** It took 1.60 s per line, against 0.075 s for the
  current linker and 0.088 s for `course_lines`. These times come from the frozen run's
  `data/courses/test/eval/run_meta.json`, measured on your 12 GB laptop GPU (device inferred, not
  recorded). Qwen3-Reranker-4B takes 7.58 GiB of GPU memory. It runs on a CPU only when asked, and
  is very slow there.
