# Experiment 18: course lines, linker vs the EC's ESCO Open Access Mapping tool

Branch `course-lines`. Course texts are public information (decided 28 Nov 2026). The primary numbers rest on LLM
labels from Claude, the same model family that wrote this code. The Gemini relabelling and your
60-row human check are now in (see "Rater conditions" and the side-by-side headline). The final
test on new course pages is done: see "Final test" right below.

## Final test (new course pages)

The [pre-registered plan](../../../docs/experiments/18_final_test_plan.md) was run once, on 27–28 Nov 2026, and nothing was tuned on the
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

## Update 26 Nov: one labelling condition for every row

The first version of this report mixed two labelling conditions (see "Labelling conditions"
below):
- the original 608 rows had Claude labels made with truncated definitions and the older short
  rule;
- the 1,105 new rows had full definitions and the clarified rule.

The halves map very unevenly to the variants. Of its 369 top-3 items, the 4B profile has 205 in
the new rows; the tool has 24 and the current linker none. So **all 1,713 rows were
relabelled** by 6 fresh blind Claude subagents under one condition (`claude-uniform`, now the
primary label):
- opaque ids;
- course, line, skill and the full definition;
- the clarified rule, plus "Use the definition to understand what the skill means; then judge
  only whether the line supports it."

The old labels are kept as `claude-orig` and `claude-new-overnight`.

### Headline (lenient P@3, skill groups excluded, `claude-uniform`, teacher decision applied)

| | P@3 | P@1 | strict P@3 | − current [95% CI] | courses won (of 6) | − tool [95% CI] | leave one course out: − current / − tool | mixed labels | uniform, before the teacher decision |
|---|---:|---:|---:|---|---:|---|---|---:|---:|
| current (BM25 0.4) | 0.472 | 0.577 | 0.222 | | | −0.114 [−0.174, −0.053] | | 0.496 | 0.469 |
| tool | 0.585 | 0.707 | 0.301 | +0.114 [+0.053, +0.174] | 5 | | | 0.612 | 0.572 |
| previous CPU profile (BM25 0.2, names 0.2) | 0.515 | 0.577 | 0.241 | +0.043 [+0.010, +0.073] | 4 | −0.070 [−0.146, −0.003] | not picked (below) | 0.553 | 0.512 |
| **CPU profile `course_lines` now: BM25 0.2, names 0.4** | 0.531 | 0.593 | 0.249 | +0.060 [+0.017, +0.098] | 5 | −0.054 [−0.141, +0.015] | +0.039 / −0.078 | 0.550 | |
| **4B profile `course_lines_rerank` (BM25 0.1, Qwen3-4B)** | **0.726** | **0.805** | **0.382** | **+0.255 [+0.167, +0.347]** | **6** | **+0.141 [+0.040, +0.232]** | **+0.240 / +0.123** | 0.726 | 0.724 |

With skill groups on, lenient P@3 is:

| | P@3 with groups |
|---|---:|
| current | 0.504 |
| tool as shown | 0.627 |
| previous CPU profile (names 0.2) | 0.526 |
| CPU profile now (names 0.4) | 0.534 |
| 4B profile | 0.775 (+0.148 [+0.004, +0.276] over the tool) |

Occupation benchmark (nDCG@10 − current; it doesn't depend on these labels):

| | nDCG@10 − current [95% CI] |
|---|---|
| previous CPU profile (names 0.2) | −0.002 |
| CPU profile now (names 0.4) | −0.004 [−0.010, +0.002] (within noise) |
| 4B profile | +0.029 [+0.018, +0.040] |

### Headline side by side: Claude and Gemini labels

Lenient P@3, skill groups excluded, teacher decision applied to both. `rescore` prints this
table. Leave one course out (LOCO) is the selection rule's pick on each fold, so it is
given only where the rule picks that profile on the full set; where it picks another variant,
the cell names it.

| | P@3, claude | P@3, gemini | − current [95% CI], claude | − current [95% CI], gemini | courses won (of 6), claude | courses won (of 6), gemini | − tool [95% CI], claude | − tool [95% CI], gemini | LOCO − current / − tool, claude | LOCO − current / − tool, gemini |
|---|---|---|---|---|---|---|---|---|---|---|
| current (BM25 0.4) | 0.472 | 0.444 |  |  |  |  | −0.114 [−0.174, −0.053] | −0.100 [−0.124, −0.075] |  |  |
| tool | 0.585 | 0.545 | +0.114 [+0.053, +0.174] | +0.100 [+0.075, +0.124] | 5 | 6 |  |  |  |  |
| `course_lines` (BM25 0.2, names 0.4) | 0.531 | 0.488 | +0.060 [+0.017, +0.098] | +0.043 [+0.012, +0.071] | 5 | 4 | −0.054 [−0.141, +0.015] | −0.057 [−0.111, −0.011] | +0.039 / −0.078 | +0.013 / −0.085 |
| previous `course_lines` (BM25 0.2, names 0.2) | 0.515 | 0.472 | +0.043 [+0.010, +0.073] | +0.027 [+0.000, +0.056] | 4 | 4 | −0.070 [−0.146, −0.003] | −0.073 [−0.115, −0.026] | not picked (BM25 0.2, names 0.4) | not picked (BM25 0.2, names 0.4) |
| `course_lines_rerank` (BM25 0.1, Qwen3-4B) | 0.726 | 0.626 | +0.255 [+0.167, +0.347] | +0.182 [+0.127, +0.224] | 6 | 6 | +0.141 [+0.040, +0.232] | +0.081 [+0.027, +0.120] | +0.240 / +0.123 | not picked (BM25 0.2, Qwen3-4B) |

- **Both raters rank the systems the same way:** current < previous CPU profile < CPU profile
  < tool < 4B profile. Gemini's numbers are lower across the board, but the gaps point the same
  way.
- **CPU profile:** the rule picks BM25 0.2, names 0.4 on the full set under both raters. On
  leave-one-course-out folds it picks it 5 of 6 times under Claude, but only 2 of 6 under
  Gemini; the other Gemini folds pick names 0.4–0.6 neighbours. Under Gemini it stays
  significantly behind the tool: −0.057 [−0.111, −0.011].
- **4B profile:** it beats the tool under both raters. With Gemini labels the gap is
  +0.081 [+0.027, +0.120], against +0.141 under Claude. Gemini's rule prefers BM25 0.2 with the
  same reranker: +0.030 nDCG@10 on occupations, level with BM25 0.1 (+0.029).

### The teacher-training decision

The rule says "teach X" skills are wrong unless the course trains teachers. Before the uniform
relabelling, nothing said whether plurilingual-intercultural-education does, and the subagents
disagreed. Its 25 teach/educate rows had uniform labels of 1 right, 10 borderline and 14 wrong.
Some pairs were inconsistent: "teach languages" was borderline on one learning outcome and wrong
on a similar one.

**Decision (yours): plurilingual-intercultural-education trains teachers; no other course does.**
- The other 5 courses' 53 teach/educate rows were all labelled wrong already, so no other course
  got a teacher-training reading.
- The 25 rows were relabelled by one fresh blind subagent, with the same prompt plus "This
  course trains teachers." The result is 3 right, 14 borderline and 8 wrong.
- **12 rows changed:** 8 wrong → borderline, 2 borderline → right, 2 borderline → wrong. Its
  labels (`claude_uniform/teach_01.labels.csv`) override the batch labels of those rows. The
  batch label files are unchanged.
- **Gemini gets the same decision**, in `gemini_web/GEMINI_PROMPT.md`: "Course decision: the
  course plurilingual-intercultural-education trains teachers; no other course here does." The
  chunks didn't need regenerating: rebuilt from scratch, they are byte-identical.

Effect on lenient P@3:

| | P@3 before → after | plurilingual course after |
|---|---|---:|
| current | 0.469 → 0.472 | 0.73 |
| tool | 0.572 → 0.585 | 0.89 |
| CPU profile | 0.512 → 0.515 | 0.80 |
| 4B profile | 0.724 → 0.726 | 0.82 |

The tool gains most: its plurilingual top 3 holds more "teach languages"-type items. So the
4B-vs-tool gap shrinks from +0.152 to **+0.141 [+0.040, +0.232]**.

### What changed against the mixed labels

- **Every system except the 4B profile loses some P@3.** The uniform condition is stricter on
  the original rows: their right/borderline share falls from 0.535 to 0.503. It is more lenient
  on the new rows: 0.417 to 0.446.
  - The current linker and the tool sit almost entirely in the original rows, so they drop.
  - The 4B profile's items are split between the halves, so the two shifts roughly cancel and it
    stays at 0.726.
- **The 4B-vs-tool gap grows** from +0.114 [−0.000, +0.193] to +0.141 [+0.040, +0.232]. The
  interval no longer touches 0, and leaving one course out gives +0.123.
- **The 4B profile still loses tourism economics** to the tool: 0.42 against 0.47.

### The two profiles' winner status

- **`course_lines_rerank` (BM25 0.1, Qwen3-Reranker-4B): still the overall winner** under the
  fixed rule, on the full set and on 4 of 6 leave-one-course-out folds. The other 2 folds pick
  "BM25 0.0, cleaned, Qwen3-4B", a near-identical neighbour.
- **`course_lines` (BM25 0.2, names 0.2) is no longer the CPU winner.**
  - The rule's dev-only pick is now "BM25 0.2, names 0.4": 0.531, 5 of 6 courses. I benchmarked
    it on occupations: −0.004 [−0.010, +0.002], within noise. So, unlike the earlier pick, it
    passes. The rule picks it on the full set and on 5 of 6 leave-one-course-out folds (the
    molecular biology fold picks BM25 0.1, names 0.2): +0.039 over the current linker, −0.078
    against the tool. (An earlier version of this report said "all 6 folds, +0.057 / −0.059";
    the selection file never said that.)
  - `course_lines` scores 0.515 and wins 4 of 6 courses.
  - **Switched under the decision rule below** (26 Nov): `PROFILES` in `src/linker.py`, the
    `course_lines` top 3 in `tests/fixtures/course_lines_top3.json` (75 of 123 lines change),
    and the tests. The full suite passes, including parity of the default with 3645d54f. Both CPU candidates stay well behind the tool either way. The
    difference between them (0.016) is small against the intervals, and it is sensitive to
    labelling details: the teacher decision alone moved the pick.
- The 0.6B reranker is about level with the tool and still loses on occupations.

### Decision rule for the CPU profile (fixed 26 Nov, before the Gemini labels and the human check)

1. After the Gemini rescore, rerun the fixed CPU selection rule **separately** with
   `claude-uniform` and with `gemini-uniform`. The rule is `select` in
   `experiments/18_course_lines.py`, applied to the configurations that pass the occupation
   benchmark (nDCG@10 within noise of the current linker).
2. **Switch `course_lines` to BM25 0.2, names 0.4 only if** it is the rule's pick under **both**
   raters **and** your human check doesn't contradict it.
3. **Otherwise keep the current profile** (BM25 0.2, names 0.2). The final test on new course
   pages decides.

A limit of step 2: the 60 human-check rows were sampled for the 4B-vs-tool comparison, not
for names 0.2 against 0.4. So the check can only contradict the switch indirectly. That would
be low agreement with both raters, or a systematic disagreement on the rows involved. It can't
confirm a 0.016 difference.

**Outcome (26 Nov): switched.**
1. Occupation benchmark: −0.004 [−0.010, +0.002], within noise. It passes.
2. The rule's CPU pick is BM25 0.2, names 0.4 under `claude-uniform` and under
   `gemini-uniform`.
3. The human check doesn't contradict it. Your agreement is 0.77 (kappa 0.65) with
   `claude-uniform` and 0.62 (kappa 0.43) with `gemini-uniform`: not low with both.

### Rater conditions

- **Claude labels are primary**, decided before the Gemini labels and the human check.
  `gemini-uniform` is a secondary rater.
- **Gemini web, model "Auto".** The fixed models (Everyday help / Deeper analysis / Code &
  complex work) were locked on the account, so the model behind each chat is unknown and may
  differ between the 9 chunks. Each chunk was a fresh chat with the prompt pasted as text and the
  chunk attached as a file. Pasting the whole chunk didn't work: the input box cuts text at about
  32,000 characters. In every chat Gemini read the file with its code tool before answering.
  All 9 answers passed `check-gemini` first time. The log is
  `gemini_web/out/LOG.md`.
- **Drift against the original Gemini labels** (608 rows): agreement 0.71, kappa 0.51 on three
  verdicts, below the 0.8 bar. This run is more lenient: right/borderline share 0.42 → 0.48.
  Model, prompt and fields all changed, so this is drift of the conditions, not of a model.
- **Human agreement** (60 rows): 0.77 (kappa 0.65) with `claude-uniform`, 0.62 (kappa 0.43)
  with `gemini-uniform`. On the 30 disagreement rows it is 0.83 against 0.53.
- **Don't compare the new Gemini labels with the agent repo's original Gemini numbers.** They come
  from another model setting, prompt, field set and row set. Only `gemini-orig` here is from that
  run, and it drifts as above.

### Labelling conditions

| rater × rows | course | line | skill | ESCO definition | rule | other fields shown |
|---|---|---|---|---|---|---|
| Gemini, original 608 (`gemini-orig`) | column | full | yes | full; placeholder "(not an English ESCO skill label)" on 22 | short rule, `data/courses/labels/GEMINI_PROMPT_original.md` | row number, skill URI, reuse level |
| Claude, original 608 (`claude-orig`) | column | **cut to 220–240 characters** | yes | **cut to 90–110 characters**; placeholder on 22 | older short rule | row number, skill URI, reuse level |
| Claude subagents, 1,105 new (`claude-new-overnight`) | in the id (`course:row`) | full | yes | full; blank on 97 (ESCO has none) | clarified rule | row number in the id |
| **Claude subagents, all 1,713 (`claude-uniform`, primary)** | column | full | yes | full; "(no ESCO description)" on 100 | clarified rule + the definition sentence | opaque id only |
| Gemini web "Auto", all 1,713 (`gemini-uniform`, secondary) | column | full | yes | full; "(no ESCO description)" on 100 | word for word the same as `claude-uniform`, + the teacher decision | opaque id only |
| Claude subagent, 25 teach rows of plurilingual education (overrides `claude-uniform`) | column | full | yes | full | as `claude-uniform` + "This course trains teachers." | opaque id only |
| You, 60 human-check rows | column | full | yes | full, wrapped; "(no ESCO description)" on 3 | short form of the same rule | opaque id only |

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

How the earlier labels compare with `claude-uniform`:

| comparison | rows | agreement | kappa | right/borderline share |
|---|---:|---:|---:|---|
| `claude-orig` vs `claude-uniform` | 608 | 0.83 | 0.73 | 0.535 → 0.503 |
| `claude-new-overnight` vs `claude-uniform` | 1,105 | 0.88 | 0.78 | 0.417 → 0.446 |

The overnight drift check pointed the same way on the original rows. On 50 original rows the
overnight subagents moved 4 verdicts down and none up; right/borderline fell from 24 to 21.

Notes on the relabelling:
- The prompt is in `data/courses/eval/PROMPT_claude.md`, verbatim, with each subagent's batch
  files. The batches and their labels are in `data/courses/eval/claude_uniform/`; the id key is
  `data/courses/eval/uniform.key.json`.
- `python -m experiments.18_course_lines conditions` prints all of the above.
- Each subagent labelled 300 rows in 65–95 s. That is fast, though agreement with the earlier
  labels (0.83 and 0.88) argues against careless labelling.
- One subagent's counting command used a wildcard, which listed the label files of other
  batches. It reports that it didn't open them.
- Two subagents report that broad fields with no ESCO description (ISCED-F "… not elsewhere
  classified") were mostly marked borderline. One treated the plurilingual education course as
  teacher training, so its "teach X" skills could be right.
- The human-check rows were chosen with the earlier mixed labels (`claude-mixed`).
  `human-agree` uses `claude-uniform` as the primary label for agreement and the corrected
  gaps, and reports `claude-mixed` as a secondary version.
  - Category membership stays as sampled, and the output says so.
  - Your confirmation rates come from the sampled one-sided rows, split by each column's own
    verdict.
  - A fake-label check shows each column reproduces its own gap: +0.141 for `claude-uniform`
    and +0.114 for `claude-mixed`.

**Everything below this line is the first version of the report, with the mixed labels**
(`claude-mixed`: `claude-orig` on the 608, `claude-new-overnight` on the new rows). It is kept for
reference; `score --rater claude-mixed` reproduces it exactly. The current per-variant numbers are
in `results/course_lines_scores.csv` and `results/course_lines_selection.json`.

---

## How it was done

| step | what |
|---|---|
| pool | 140 variants × 123 lines (data/courses/eval/variants_top3.json): BM25 weight 0.0–0.4, line cleaning on/off, two query-prompt variants, name-level dense fusion (BM25 weight × name weight grid), Qwen3-Reranker-0.6B and -4B over the top 50 of each BM25/cleaning first stage, and all of these again with skill groups on. 1,713 (line, concept) rows; all 608 original rows reused; 1,105 new rows. |
| labels | The 1,105 new rows were split into blind batches (id, line, candidate label, ESCO definition; shuffled, no source), labelled by 4 fresh Claude subagents with the rule only, as `claude-new`. The definition was included because the original raters saw it. The cap of 2,500 was not reached, so every variant is fully labelled. `merge` checks the sha256 of the original sheets before and after: unchanged. |
| drift check | 50 random original Claude-rater rows, relabelled blind: agreement **0.92** (lenient 0.94, strict 0.98). |
| extra consistency check | A fifth subagent relabelled 60 new rows blind: agreement 0.90 (lenient 0.93; by labelling agent 0.85 / 0.90 / 0.95). I added this check because those three agents labelled very fast. It shows no sign of shifted rows. |
| selection rule | Fixed in code before any new label existed (`select` in experiments/18_course_lines.py): beat the current linker on the primary metric, with at least one grid neighbour that also does; win on at least 2/3 of the courses; best score wins, and within 0.01 the simpler or cheaper one does. |

## Every variant

Claude labels, the 123 dev lines; intervals from resampling courses, paired; courses won = on
how many of the 6 courses the variant's lenient P@3 is higher than the current linker's. The
"with groups" columns are the same variant with the skill-groups flag on; for the tool, its top 3
as shown.

| variant | family | P@3 lenient | P@3 strict | P@1 lenient | P@1 strict | P@3 len − current [95% CI] | courses won (of 6) | P@3 len − tool [95% CI] | with groups: P@3 len | with groups: − current [CI] | with groups: courses won |
|---|---|---:|---:|---:|---:|---|---:|---|---:|---|---:|
| bm25 0.4 | a: current and tool | 0.496 | 0.203 | 0.634 | 0.350 |  |  | -0.117 [-0.157, -0.062] | 0.526 | +0.030 [0.003, 0.072] | 3 |
| tool | a: current and tool | 0.612 | 0.271 | 0.715 | 0.398 | +0.117 [0.062, 0.157] | 5 |  | 0.660 | | |
| bm25 0.0 | b: BM25 weight | 0.518 | 0.209 | 0.642 | 0.341 | +0.022 [-0.039, 0.076] | 3 | -0.095 [-0.17, -0.029] | 0.583 | +0.087 [-0.006, 0.182] | 4 |
| bm25 0.1 | b: BM25 weight | 0.518 | 0.217 | 0.650 | 0.358 | +0.022 [-0.034, 0.066] | 3 | -0.095 [-0.164, -0.03] | 0.585 | +0.089 [0.003, 0.179] | 4 |
| bm25 0.2 | b: BM25 weight | 0.520 | 0.214 | 0.642 | 0.366 | +0.024 [-0.012, 0.054] | 3 | -0.092 [-0.153, -0.032] | 0.572 | +0.076 [0.008, 0.155] | 4 |
| bm25 0.3 | b: BM25 weight | 0.512 | 0.209 | 0.626 | 0.341 | +0.016 [0.008, 0.026] | 5 | -0.100 [-0.145, -0.038] | 0.561 | +0.065 [0.013, 0.143] | 5 |
| bm25 0.0, clean | c: line cleaning | 0.515 | 0.217 | 0.659 | 0.350 | +0.019 [-0.023, 0.054] | 4 | -0.098 [-0.164, -0.026] | 0.583 | +0.087 [0.016, 0.173] | 4 |
| bm25 0.1, clean | c: line cleaning | 0.509 | 0.217 | 0.675 | 0.350 | +0.014 [-0.027, 0.048] | 3 | -0.103 [-0.169, -0.032] | 0.580 | +0.084 [0.011, 0.172] | 4 |
| bm25 0.2, clean | c: line cleaning | 0.518 | 0.211 | 0.667 | 0.358 | +0.022 [-0.003, 0.041] | 5 | -0.095 [-0.146, -0.035] | 0.572 | +0.076 [0.013, 0.154] | 5 |
| bm25 0.3, clean | c: line cleaning | 0.507 | 0.209 | 0.659 | 0.358 | +0.011 [0.005, 0.018] | 4 | -0.106 [-0.151, -0.048] | 0.561 | +0.065 [0.015, 0.137] | 5 |
| bm25 0.4, clean | c: line cleaning | 0.491 | 0.203 | 0.659 | 0.350 | -0.005 [-0.018, 0.006] | 1 | -0.122 [-0.167, -0.062] | 0.520 | +0.024 [0.0, 0.061] | 4 |
| prompt sts | d: query prompt | 0.461 | 0.192 | 0.585 | 0.309 | -0.035 [-0.063, -0.005] | 1 | -0.152 [-0.205, -0.097] | | | |
| prompt title | d: query prompt | 0.477 | 0.201 | 0.634 | 0.374 | -0.019 [-0.057, 0.013] | 1 | -0.136 [-0.192, -0.08] | | | |
| bm25 0.0, names 0.2 | e: name-level fusion | 0.542 | 0.228 | 0.667 | 0.366 | +0.046 [-0.02, 0.111] | 3 | -0.070 [-0.146, -0.005] | 0.596 | +0.100 [0.028, 0.165] | 5 |
| bm25 0.0, names 0.2, clean | e: name-level fusion | 0.523 | 0.220 | 0.683 | 0.366 | +0.027 [-0.028, 0.079] | 2 | -0.089 [-0.161, -0.02] | 0.580 | +0.084 [0.011, 0.151] | 4 |
| bm25 0.0, names 0.4 | e: name-level fusion | 0.550 | 0.238 | 0.667 | 0.374 | +0.054 [-0.018, 0.124] | 3 | -0.062 [-0.145, 0.008] | 0.556 | +0.060 [-0.006, 0.126] | 3 |
| bm25 0.0, names 0.4, clean | e: name-level fusion | 0.539 | 0.238 | 0.675 | 0.390 | +0.043 [-0.009, 0.085] | 4 | -0.073 [-0.133, -0.02] | 0.550 | +0.054 [0.009, 0.093] | 4 |
| bm25 0.0, names 0.6 | e: name-level fusion | 0.537 | 0.233 | 0.675 | 0.366 | +0.041 [-0.029, 0.106] | 3 | -0.076 [-0.153, -0.01] | 0.537 | +0.041 [-0.029, 0.106] | 3 |
| bm25 0.0, names 0.6, clean | e: name-level fusion | 0.542 | 0.241 | 0.667 | 0.366 | +0.046 [-0.025, 0.1] | 4 | -0.070 [-0.14, -0.013] | 0.542 | +0.046 [-0.025, 0.1] | 4 |
| bm25 0.0, names 0.8 | e: name-level fusion | 0.515 | 0.228 | 0.667 | 0.382 | +0.019 [-0.07, 0.086] | 3 | -0.098 [-0.173, -0.043] | 0.515 | +0.019 [-0.068, 0.086] | 3 |
| bm25 0.0, names 0.8, clean | e: name-level fusion | 0.537 | 0.247 | 0.659 | 0.390 | +0.041 [-0.043, 0.106] | 4 | -0.076 [-0.152, -0.023] | 0.537 | +0.041 [-0.045, 0.106] | 4 |
| bm25 0.0, names 1.0 | e: name-level fusion | 0.491 | 0.230 | 0.650 | 0.350 | -0.005 [-0.086, 0.054] | 3 | -0.122 [-0.185, -0.072] | 0.491 | -0.005 [-0.086, 0.054] | 3 |
| bm25 0.0, names 1.0, clean | e: name-level fusion | 0.496 | 0.228 | 0.642 | 0.374 | +0.000 [-0.08, 0.061] | 3 | -0.117 [-0.182, -0.058] | 0.496 | +0.000 [-0.08, 0.061] | 3 |
| bm25 0.1, names 0.2 | e: name-level fusion | 0.553 | 0.228 | 0.659 | 0.341 | +0.057 [-0.003, 0.11] | 5 | -0.060 [-0.135, 0.008] | 0.591 | +0.095 [0.028, 0.153] | 5 |
| bm25 0.1, names 0.2, clean | e: name-level fusion | 0.547 | 0.225 | 0.691 | 0.382 | +0.051 [0.006, 0.092] | 4 | -0.065 [-0.132, 0.003] | 0.577 | +0.081 [0.028, 0.12] | 5 |
| bm25 0.1, names 0.4 | e: name-level fusion | 0.556 | 0.233 | 0.659 | 0.374 | +0.060 [0.003, 0.122] | 5 | -0.057 [-0.129, 0.006] | 0.558 | +0.062 [0.009, 0.122] | 5 |
| bm25 0.1, names 0.4, clean | e: name-level fusion | 0.547 | 0.233 | 0.675 | 0.382 | +0.051 [0.003, 0.094] | 5 | -0.065 [-0.126, -0.006] | 0.545 | +0.049 [0.011, 0.079] | 5 |
| bm25 0.1, names 0.6 | e: name-level fusion | 0.542 | 0.236 | 0.667 | 0.366 | +0.046 [-0.037, 0.109] | 4 | -0.070 [-0.153, -0.009] | 0.542 | +0.046 [-0.037, 0.109] | 4 |
| bm25 0.1, names 0.6, clean | e: name-level fusion | 0.547 | 0.236 | 0.650 | 0.366 | +0.051 [-0.02, 0.106] | 4 | -0.065 [-0.142, -0.011] | 0.545 | +0.049 [-0.02, 0.1] | 4 |
| bm25 0.1, names 0.8 | e: name-level fusion | 0.526 | 0.228 | 0.642 | 0.358 | +0.030 [-0.05, 0.086] | 4 | -0.087 [-0.157, -0.036] | 0.528 | +0.033 [-0.044, 0.086] | 4 |
| bm25 0.1, names 0.8, clean | e: name-level fusion | 0.515 | 0.233 | 0.642 | 0.366 | +0.019 [-0.048, 0.068] | 4 | -0.098 [-0.157, -0.05] | 0.518 | +0.022 [-0.04, 0.068] | 4 |
| bm25 0.2, names 0.2 | e: name-level fusion | 0.553 | 0.220 | 0.650 | 0.366 | +0.057 [0.027, 0.085] | 6 | -0.060 [-0.117, 0.006] | 0.556 | +0.060 [0.03, 0.086] | 6 |
| bm25 0.2, names 0.2, clean | e: name-level fusion | 0.545 | 0.222 | 0.667 | 0.382 | +0.049 [0.024, 0.073] | 5 | -0.068 [-0.124, -0.009] | 0.547 | +0.051 [0.028, 0.07] | 5 |
| bm25 0.2, names 0.4 | e: name-level fusion | 0.550 | 0.233 | 0.650 | 0.374 | +0.054 [0.005, 0.103] | 5 | -0.062 [-0.124, -0.007] | 0.547 | +0.051 [0.0, 0.1] | 4 |
| bm25 0.2, names 0.4, clean | e: name-level fusion | 0.539 | 0.233 | 0.659 | 0.390 | +0.043 [0.006, 0.072] | 5 | -0.073 [-0.127, -0.023] | 0.537 | +0.041 [0.0, 0.071] | 4 |
| bm25 0.2, names 0.6 | e: name-level fusion | 0.534 | 0.233 | 0.642 | 0.333 | +0.038 [-0.03, 0.09] | 4 | -0.079 [-0.148, -0.028] | 0.537 | +0.041 [-0.028, 0.091] | 4 |
| bm25 0.2, names 0.6, clean | e: name-level fusion | 0.531 | 0.233 | 0.659 | 0.341 | +0.035 [-0.022, 0.086] | 4 | -0.081 [-0.144, -0.022] | 0.534 | +0.038 [-0.022, 0.088] | 4 |
| bm25 0.2, names 0.8 | e: name-level fusion | 0.496 | 0.220 | 0.659 | 0.350 | +0.000 [-0.058, 0.043] | 4 | -0.117 [-0.172, -0.073] | 0.496 | +0.000 [-0.058, 0.043] | 4 |
| bm25 0.2, names 0.8, clean | e: name-level fusion | 0.496 | 0.222 | 0.650 | 0.358 | +0.000 [-0.053, 0.045] | 3 | -0.117 [-0.163, -0.08] | 0.499 | +0.003 [-0.053, 0.046] | 3 |
| bm25 0.3, names 0.2 | e: name-level fusion | 0.539 | 0.222 | 0.634 | 0.358 | +0.043 [0.019, 0.061] | 5 | -0.073 [-0.116, -0.026] | 0.547 | +0.051 [0.032, 0.068] | 6 |
| bm25 0.3, names 0.2, clean | e: name-level fusion | 0.531 | 0.222 | 0.659 | 0.366 | +0.035 [0.023, 0.048] | 6 | -0.081 [-0.127, -0.026] | 0.537 | +0.041 [0.031, 0.05] | 6 |
| bm25 0.3, names 0.4 | e: name-level fusion | 0.531 | 0.220 | 0.634 | 0.366 | +0.035 [-0.011, 0.071] | 4 | -0.081 [-0.135, -0.038] | 0.528 | +0.033 [-0.015, 0.071] | 4 |
| bm25 0.3, names 0.4, clean | e: name-level fusion | 0.528 | 0.220 | 0.667 | 0.374 | +0.033 [-0.012, 0.074] | 4 | -0.084 [-0.138, -0.036] | 0.528 | +0.033 [-0.012, 0.074] | 4 |
| bm25 0.3, names 0.6 | e: name-level fusion | 0.507 | 0.217 | 0.659 | 0.350 | +0.011 [-0.039, 0.048] | 4 | -0.106 [-0.164, -0.054] | 0.507 | +0.011 [-0.037, 0.046] | 4 |
| bm25 0.3, names 0.6, clean | e: name-level fusion | 0.507 | 0.214 | 0.659 | 0.350 | +0.011 [-0.033, 0.048] | 4 | -0.106 [-0.161, -0.052] | 0.504 | +0.008 [-0.032, 0.045] | 3 |
| bm25 0.4, names 0.2 | e: name-level fusion | 0.491 | 0.198 | 0.650 | 0.366 | -0.005 [-0.04, 0.023] | 2 | -0.122 [-0.168, -0.08] | 0.485 | -0.011 [-0.036, 0.011] | 2 |
| bm25 0.4, names 0.2, clean | e: name-level fusion | 0.485 | 0.198 | 0.642 | 0.366 | -0.011 [-0.037, 0.014] | 2 | -0.127 [-0.167, -0.086] | 0.488 | -0.008 [-0.031, 0.014] | 2 |
| bm25 0.4, names 0.4 | e: name-level fusion | 0.493 | 0.203 | 0.667 | 0.358 | -0.003 [-0.037, 0.024] | 2 | -0.119 [-0.156, -0.082] | 0.493 | -0.003 [-0.037, 0.024] | 2 |
| bm25 0.4, names 0.4, clean | e: name-level fusion | 0.504 | 0.206 | 0.659 | 0.350 | +0.008 [-0.034, 0.055] | 2 | -0.108 [-0.152, -0.065] | 0.499 | +0.003 [-0.037, 0.044] | 2 |
| bm25 0.4, names 0.6 | e: name-level fusion | 0.477 | 0.206 | 0.626 | 0.333 | -0.019 [-0.059, 0.019] | 3 | -0.136 [-0.188, -0.084] | 0.472 | -0.024 [-0.061, 0.011] | 1 |
| bm25 0.4, names 0.6, clean | e: name-level fusion | 0.482 | 0.206 | 0.634 | 0.333 | -0.014 [-0.058, 0.028] | 3 | -0.130 [-0.183, -0.078] | 0.477 | -0.019 [-0.058, 0.022] | 2 |
| bm25 0.0, clean, qwen3-0.6b | f: reranker | 0.596 | 0.220 | 0.691 | 0.301 | +0.100 [0.011, 0.231] | 5 | -0.016 [-0.119, 0.118] | 0.629 | +0.133 [0.023, 0.297] | 5 |
| bm25 0.0, clean, qwen3-4b | f: reranker | 0.724 | 0.333 | 0.846 | 0.455 | +0.228 [0.128, 0.313] | 6 | +0.111 [0.007, 0.19] | 0.786 | +0.290 [0.175, 0.39] | 6 |
| bm25 0.0, qwen3-0.6b | f: reranker | 0.604 | 0.222 | 0.659 | 0.276 | +0.108 [0.014, 0.224] | 5 | -0.008 [-0.109, 0.105] | 0.637 | +0.141 [0.025, 0.293] | 5 |
| bm25 0.0, qwen3-4b | f: reranker | 0.718 | 0.347 | 0.829 | 0.431 | +0.222 [0.111, 0.311] | 6 | +0.106 [-0.009, 0.18] | 0.778 | +0.282 [0.169, 0.38] | 6 |
| bm25 0.1, clean, qwen3-0.6b | f: reranker | 0.588 | 0.217 | 0.683 | 0.293 | +0.092 [0.011, 0.205] | 5 | -0.024 [-0.119, 0.093] | 0.621 | +0.125 [0.019, 0.279] | 5 |
| bm25 0.1, clean, qwen3-4b | f: reranker | 0.721 | 0.336 | 0.846 | 0.447 | +0.225 [0.117, 0.317] | 6 | +0.108 [-0.003, 0.189] | 0.775 | +0.279 [0.164, 0.385] | 6 |
| bm25 0.1, qwen3-0.6b | f: reranker | 0.599 | 0.220 | 0.659 | 0.268 | +0.103 [0.022, 0.196] | 5 | -0.014 [-0.1, 0.078] | 0.640 | +0.144 [0.031, 0.286] | 5 |
| bm25 0.1, qwen3-4b | f: reranker | 0.726 | 0.347 | 0.837 | 0.431 | +0.230 [0.108, 0.328] | 6 | +0.114 [-0.0, 0.193] | 0.775 | +0.279 [0.169, 0.38] | 6 |
| bm25 0.2, clean, qwen3-0.6b | f: reranker | 0.583 | 0.217 | 0.683 | 0.293 | +0.087 [0.008, 0.199] | 5 | -0.030 [-0.121, 0.086] | 0.626 | +0.130 [0.022, 0.288] | 5 |
| bm25 0.2, clean, qwen3-4b | f: reranker | 0.715 | 0.336 | 0.837 | 0.455 | +0.220 [0.113, 0.313] | 5 | +0.103 [-0.011, 0.187] | 0.775 | +0.279 [0.165, 0.388] | 6 |
| bm25 0.2, qwen3-0.6b | f: reranker | 0.596 | 0.225 | 0.667 | 0.276 | +0.100 [0.017, 0.19] | 4 | -0.016 [-0.114, 0.07] | 0.642 | +0.146 [0.034, 0.292] | 5 |
| bm25 0.2, qwen3-4b | f: reranker | 0.724 | 0.350 | 0.829 | 0.431 | +0.228 [0.111, 0.321] | 6 | +0.111 [-0.003, 0.191] | 0.780 | +0.285 [0.172, 0.386] | 6 |
| bm25 0.3, clean, qwen3-0.6b | f: reranker | 0.588 | 0.222 | 0.699 | 0.301 | +0.092 [0.008, 0.205] | 5 | -0.024 [-0.126, 0.093] | 0.618 | +0.122 [0.013, 0.276] | 5 |
| bm25 0.3, clean, qwen3-4b | f: reranker | 0.726 | 0.333 | 0.854 | 0.447 | +0.230 [0.136, 0.317] | 6 | +0.114 [0.016, 0.19] | 0.786 | +0.290 [0.183, 0.396] | 6 |
| bm25 0.3, qwen3-0.6b | f: reranker | 0.596 | 0.220 | 0.667 | 0.276 | +0.100 [0.012, 0.196] | 4 | -0.016 [-0.114, 0.074] | 0.637 | +0.141 [0.028, 0.289] | 5 |
| bm25 0.3, qwen3-4b | f: reranker | 0.715 | 0.347 | 0.829 | 0.423 | +0.220 [0.101, 0.311] | 5 | +0.103 [-0.014, 0.179] | 0.775 | +0.279 [0.159, 0.389] | 6 |
| bm25 0.4, clean, qwen3-0.6b | f: reranker | 0.588 | 0.228 | 0.715 | 0.309 | +0.092 [0.014, 0.19] | 5 | -0.024 [-0.115, 0.074] | 0.615 | +0.119 [0.021, 0.259] | 5 |
| bm25 0.4, clean, qwen3-4b | f: reranker | 0.721 | 0.333 | 0.862 | 0.455 | +0.225 [0.134, 0.302] | 6 | +0.108 [0.01, 0.182] | 0.791 | +0.295 [0.185, 0.404] | 6 |
| bm25 0.4, qwen3-0.6b | f: reranker | 0.593 | 0.230 | 0.683 | 0.276 | +0.098 [0.009, 0.192] | 4 | -0.019 [-0.12, 0.069] | 0.626 | +0.130 [0.014, 0.281] | 5 |
| bm25 0.4, qwen3-4b | f: reranker | 0.718 | 0.350 | 0.837 | 0.439 | +0.222 [0.111, 0.311] | 5 | +0.106 [-0.01, 0.183] | 0.775 | +0.279 [0.159, 0.391] | 6 |

Gemini, for reference, only where the original 608 rows cover a variant: the current linker
scores lenient P@3 0.393 and strict 0.182; the tool with groups scores 0.524 and 0.242.
Every other variant needs new rows, which have no Gemini label yet.

## Family curves (lenient P@3, Claude, groups excluded; the current linker is 0.496)

| family | curve | verdict |
|---|---|---|
| BM25 weight | 0.0: 0.518 · 0.1: 0.518 · 0.2: 0.520 · 0.3: 0.512 · 0.4: 0.496 | Flat gain of about +0.02 below 0.4. Only 0.3's interval is above 0. Lowering the weight costs the occupation benchmark (0.2: −0.007). |
| line cleaning | at BM25 0.0–0.4: 0.515 · 0.509 · 0.518 · 0.507 · 0.491 | No gain: P@3 is 0.002–0.009 lower than without cleaning at every weight, though P@1 is +0.016 to +0.033 higher. **Not adopted.** |
| query prompt | current 0.496 · title: preferred label 0.477 · symmetric similarity (sts) 0.461 | Both worse (sts −0.035 [−0.063, −0.005]). The current code does embed lines with EmbeddingGemma's query prompt (`task: search result \| query: `), and that stays. |
| name-level fusion (raw lines) | BM25 0.0: 0.542 / 0.550 / 0.537 / 0.515 / 0.491; BM25 0.1: 0.553 / 0.556 / 0.542 / 0.526; BM25 0.2: 0.553 / 0.550 / 0.534 / 0.496; BM25 0.3: 0.539 / 0.531 / 0.507; BM25 0.4: 0.491 / 0.493 / 0.477 (name weight 0.2 / 0.4 / 0.6 / 0.8 / 1.0) | A broad plateau at BM25 0.1–0.2 and name weight 0.2–0.4 (0.550–0.556). It falls with a high name weight or BM25 at 0.4. With cleaning the grid is level on average (−0.002; from −0.019 to +0.022 per grid point). |
| reranker, Qwen3-Reranker-0.6B | over BM25 0.0–0.4 first stages: 0.604 · 0.599 · 0.596 · 0.596 · 0.593 (cleaned 0.583–0.596) | +0.10 over the current linker, about level with the tool (−0.008 [−0.109, +0.105]); loses 0.030 nDCG@10 on occupations. |
| reranker, Qwen3-Reranker-4B | 0.718 · 0.726 · 0.724 · 0.715 · 0.718 (cleaned 0.715–0.726) | +0.22 to +0.23 whatever the first stage: the most robust result here. |

Not tested: name-level fusion combined with a reranker, and the bge-reranker-v2-m3 reranker.

## Winners (rule of step D)

| | configuration | lenient P@3 | − current [CI] | courses won | − tool [CI] | leave one course out: − current / − tool | occupation nDCG@10 − current [CI] |
|---|---|---:|---|---:|---|---|---|
| CPU, rule on dev only | BM25 0.1, names 0.4 | 0.556 | +0.060 [+0.003, +0.122] | 5 | −0.057 [−0.129, +0.006] | +0.024 / −0.087 | **−0.011 [−0.018, −0.004]: drops** |
| **CPU, adopted** (`profile="course_lines"`) | **BM25 0.2, names 0.2** | 0.553 | +0.057 [+0.027, +0.085] | **6** | −0.060 [−0.117, +0.006] | +0.054 / −0.057 | −0.002 [−0.007, +0.002]: within noise |
| **overall** (`profile="course_lines_rerank"`) | **BM25 0.1, Qwen3-Reranker-4B** | **0.726** | **+0.230 [+0.108, +0.328]** | **6** | **+0.114 [−0.000, +0.193]** | **+0.194 / +0.083** | **+0.029 [+0.018, +0.040]** |

- **The CPU winner was replaced** because the rule's dev-only pick loses on occupations. The
  next-best candidate that doesn't drop is "BM25 0.2, names 0.2". I also benchmarked BM25 0.1
  with names 0.2 (−0.009, drops), BM25 0.3 (−0.002, within noise) and BM25 0.3 with names 0.2
  (+0.002, within noise). The leave-one-course-out figure of +0.054 applies the same rule to the
  three candidates that pass the benchmark; it picks "BM25 0.2, names 0.2" on every fold.
- The overall rule picks the 4B model over the 0.6B because the 0.6B is more than 0.01 lower on
  dev (0.604 against 0.726) and loses on occupations.
- With skill groups on, the 4B configuration scores 0.775 against the tool's 0.660 as shown
  (+0.115). The CPU configuration scores 0.556 against 0.660.
- Strict P@3 (Claude):

  | | strict P@3 |
  |---|---:|
  | current | 0.203 |
  | tool | 0.271 |
  | CPU | 0.220 |
  | 4B | 0.347 |

## Results by course (lenient P@3, Claude, groups excluded)

| | industrial electronics | maths and statistics | molecular and cell biology | plurilingual education | programming | tourism economics |
|---|---:|---:|---:|---:|---:|---:|
| current | 0.53 | 0.40 | 0.52 | 0.73 | 0.39 | 0.50 |
| tool | 0.60 | 0.54 | 0.67 | 0.71 | 0.55 | **0.67** |
| BM25 0.2, names 0.2 | 0.61 | 0.43 | 0.54 | 0.80 | 0.49 | 0.52 |
| BM25 0.1, Qwen3-4B | **0.79** | **0.76** | **0.80** | 0.76 | **0.73** | 0.52 |

**Single-course dependence:** tourism economics is the one course where the 4B configuration
doesn't beat the tool (0.52 against 0.67; 0.81 for the tool with groups, from "travel, tourism
and leisure" on many lines). The 4B model's gain over the current linker holds on all 6 courses.
The CPU profile is above the tool only on plurilingual education (0.80 against 0.71) and,
by 0.01, on industrial electronics.

## Regression check: the occupation benchmark

The test split has 608 English descriptions. The current linker reproduces results/fusion_test.csv
to 6 decimals (nDCG@10 0.379395, P@10 0.291612, R@10 0.155352). MRR reads 0.6960 against 0.6998
because `bench` keeps only the top 10. Run-to-run noise is zero: the scores are deterministic, and
the rerun gave identical values. The noise used here is the paired 95% interval over occupations.

| variant | nDCG@10 | P@10 | − current nDCG@10 [CI] | − current P@10 [CI] | ms per description (GPU) |
|---|---:|---:|---|---|---:|
| current | 0.3794 | 0.2916 | | | 84 |
| BM25 0.2 | 0.3725 | 0.2849 | −0.007 [−0.011, −0.003] | −0.007 [−0.012, −0.002] | 97 |
| BM25 0.2, cleaned | 0.3725 | 0.2849 | −0.007 [−0.011, −0.003] | −0.007 [−0.012, −0.002] | 93 |
| BM25 0.3 | 0.3777 | 0.2903 | −0.002 [−0.004, +0.001] | −0.001 [−0.005, +0.002] | 89 |
| BM25 0.1, names 0.4 | 0.3683 | 0.2811 | −0.011 [−0.018, −0.004] | −0.011 [−0.017, −0.004] | 94 |
| BM25 0.1, names 0.2 | 0.3704 | 0.2821 | −0.009 [−0.015, −0.004] | −0.010 [−0.016, −0.004] | 89 |
| **BM25 0.2, names 0.2** | 0.3773 | 0.2890 | −0.002 [−0.007, +0.002] | −0.003 [−0.008, +0.003] | 97 |
| BM25 0.3, names 0.2 | 0.3810 | 0.2934 | +0.002 [−0.002, +0.005] | +0.002 [−0.002, +0.006] | 98 |
| BM25 0.0, Qwen3-0.6B | 0.3495 | 0.2729 | −0.030 [−0.041, −0.018] | −0.019 [−0.029, −0.009] | 402 |
| **BM25 0.1, Qwen3-4B** | **0.4083** | **0.3247** | **+0.029 [+0.018, +0.040]** | **+0.033 [+0.023, +0.043]** | 2,389 |

The query-prompt family has no benchmark run: both prompt variants lose on dev, so neither was a
candidate.

## Costs

| | GPU, per line | CPU, per line | memory | index on disk |
|---|---:|---:|---|---|
| current | 59 ms | 153 ms | (as before) | as before |
| `course_lines` (BM25 0.2, names 0.2) | 75 ms | 156 ms | + 312 MB in RAM | + 312 MB: 101,488 label vectors × 768, float32 (`data/embeddings/embeddinggemma_en_names_*.npy`); encoded once in 73 s on the GPU |
| `course_lines_rerank` (BM25 0.1, Qwen3-4B, top 50) | **1.50 s** (measured on all 123 lines) | not measured | 7.58 GiB GPU (bf16 weights loaded as fp16) | Qwen3-Reranker-4B, 7.5 GB, already cached |
| Qwen3-0.6B, for reference | ~0.26 s (5.2 ms per pair × 50) | not measured | 1.14 GiB GPU | 1.2 GB |

The 4B model wasn't run on the CPU: `resolve_device` refuses the CPU for rerankers. Experiment 14
notes about 3 pairs per second on a CPU, which would be roughly 15–20 s per line; that is an
estimate, not a measurement.

## Problems and caveats

- **The labels are LLM labels from the same family as the code** (Claude). The drift check (0.92)
  and the consistency recheck (0.90) show the labelling is stable, not that it is right. A second
  risk is specific to the winner: an LLM reranker may pick what LLM raters like. That is why
  the Gemini rescore and your human check matter most for the 4B result.
- **The intervals are over 6 courses**, so treat them as rough. Several of them touch 0, for
  example the 4B model against the tool (+0.114 [−0.000, +0.193]).
- **The tool without groups is a choice:** its first 3 distinct non-group concepts from its top 5.
  The earlier audit instead counted groups as wrong.
- **Raters disagree on whether the plurilingual and intercultural education course trains
  teachers.** Under the rule, that decides whether "teach X" counts there.
- **Resolver bug, found and fixed:** a tool label that names both a skill and a skill group
  ("mathematics", "working in teams") resolved to the group. With skills first, the tool's top 3
  is again identical to the original sheet on all 123 lines.
- **The tests cost 7 hours.** The test module cached every linker it built, and the
  EmbeddingGemma copies plus the 4B reranker overflowed the 12 GB GPU into shared memory. It now
  holds one linker at a time and frees the GPU between them; the whole suite runs in 5 minutes.
  This cost the night most of its time.
- **The 4B profile is not bit-exact against the experiment.** Its fp16 scores depend on which
  pairs share a batch, which swapped near-ties on 6 of 123 lines. The test accepts swaps only
  between scores within 0.01 at the same rank.
- **Not done:** a docs/experiments entry (the first brief asked for one at the end). Name-level
  fusion plus a reranker was not tried, nor was bge-reranker-v2-m3. The 4B model wasn't timed on
  the CPU.
- No skipped steps otherwise. All 140 variants are fully labelled with Claude labels; none has
  a Gemini label on its new rows yet.

## Reproduce

```
python -m experiments.18_course_lines pool          # 140 variants; resumes from data/courses/eval/parts/
python -m experiments.18_course_lines label-prep    # blind batches for the labelling subagents
python -m experiments.18_course_lines uniform-prep  # one condition: opaque Claude batches + Gemini chunks for all 1,713 rows
python -m experiments.18_course_lines merge         # every label column -> fixed evaluation set
python -m experiments.18_course_lines teach-prep    # the 25 teach rows of plurilingual education, for the teacher decision
python -m experiments.18_course_lines merge         # again, with teach_01.labels.csv
python -m experiments.18_course_lines conditions    # drift and the headline by half
python -m experiments.18_course_lines score         # step C, plus the selection rule and leave-one-course-out of step D
python -m experiments.18_course_lines bench "bm25 0.2, names 0.2" "bm25 0.1, qwen3-4b"   # step E
python -m unittest discover tests                   # step F
python -m src.linker --lang en --profile course_lines "Learn the fundamental concepts of electronics."
```

## Checklist

1. **Human check first.** Run this and label all 60 rows:
   ```
   .venv/bin/python -m experiments.18_course_lines label
   ```
   Each screen shows course, line, skill and the ESCO definition. Keys: 1 right, 2
   borderline, 3 wrong, b back, s skip, q quit. It saves after every key and resumes where you
   stopped. Don't open `human_check.answers.json` or any file listed in section 7 of
   `data/courses/eval/gemini_web/HOWTO.md` until you finish.
2. **Gemini labels.** Follow `data/courses/eval/gemini_web/HOWTO.md`: 9 chunks (1,713 rows,
   every row of the evaluation set), each checked with `check-gemini`. Then run
   `merge-gemini`, then `rescore`, which starts with a drift check against the original 608
   Gemini labels.
3. **Then** run `human-agree`.
4. **Final test.** Done (27–28 Nov 2026), as pre-registered: see "Final test" at the top.
5. **Nothing goes into esco-course-agent before its teacher study.**
