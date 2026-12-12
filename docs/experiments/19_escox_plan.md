# Experiment 19: ESCOX as an external baseline on course lines (plan)

Written on 12 Dec 2026, **before ESCOX has been run on any dev or test line**, and committed and pushed
before any scored run. It is modelled on [18_final_test_plan.md](18_final_test_plan.md) and reuses that
experiment's lines, rater instructions, definitions and scoring. It is **exploratory**: an external
baseline for the paper, not part of experiment 18's pre-registration or of the teacher study in
esco-course-agent. Any change after a scored run is made in a separate, dated commit that says why, and
the results report both the original and the changed analysis.

Base: branch `escox-baseline`, from `e90409f` (head of `course-lines`, "Experiment 18 wrap-up"), the
commit that holds experiment 18's test results. Nothing existing is changed: new files only.

## 1. The system: ESCOX

- **What it is.** ESCOX, "ESCOX: A tool for skill and occupation extraction using LLMs from unstructured
  text", Kavargyris, Georgiou, Papaioannou, Petrakis, Mittas, Angelis, *Software Impacts* (2025), article
  100772, doi:10.1016/j.simpa.2025.100772, developed in the SKILLAB Horizon project. The citation and the
  DOI are taken from the code repository's "Related Publication" section
  (github.com/KonstantinosPetrakis/esco-skill-extractor). The article page itself could not be read from
  this laptop (ScienceDirect refused the request), so the paper's code-metadata table, and whether it names
  this exact repository and version, are **not verified**.
- **Code.** PyPI `esco-skill-extractor` **0.1.18**, MIT licence (package metadata and LICENSE file,
  "Copyright 2024 Konstantinos Petrakis"), installed in its own venv (`~/.venvs/escox`, Python 3.12,
  sentence-transformers 6.3.0, torch 2.15.0), outside this repository.
- **Model.** `sentence-transformers/all-MiniLM-L6-v2`, the package default, Hugging Face revision
  `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`.
- **Skills.** The package's own `data/skills.csv`: 13,939 skills, each embedded from one text (preferred
  label, alternative labels and description run together). Its 13,939 URIs are **exactly** the 13,939
  skill URIs of the ESCO v1.2.1 files this repository uses (checked 12 Dec: none on one side only, none a
  skill group). URIs alone can't tell v1.2.0 from v1.2.1; the package does not state its version.
- **Method, as coded** (`SkillExtractor._get_entity`). A text is cut into fragments on line breaks, tabs,
  `.`, `,`, `;` and the strings `and` and `or`, including inside words (so "standard" splits). Each
  fragment is embedded; for each fragment, its single most similar skill (cosine) is kept if the cosine is
  above the threshold; the text's skills are the distinct kept ones. **The default skill threshold is 0.6**
  (`skills_threshold=0.6`), not 0.8 as first assumed. The docstring says 0.45; the code's 0.6 is used.
  Scores are not returned by `get_skills`.

## 2. Inputs

The same lines as experiment 18, read the same way (the EC tool's split; non-noise lines only):
- **Test (primary):** the 6 test courses, **108 lines** (`data/courses/test/esco-tool/*.json`).
- **Dev (secondary):** the 6 dev courses, **123 lines** (`data/courses/esco-tool/*.json`). Fair as a
  second set, because ESCOX was not tuned on it. Our linker's profiles *were* chosen on dev, so on dev
  the comparison favours our linker; dev is reported, the claims use test.

Each line is given to ESCOX alone, as its whole input text.

## 3. Ranking

P@3 needs a top 3 per line. `get_skills` exposes no scores, so the top 3 is taken from ESCOX's own parts,
without changing its method:
- the line is cut into fragments by ESCOX's own `_texts_to_tokens`;
- each fragment is embedded by ESCOX's model, normalised, as `_get_entity` does;
- a skill's score for the line is its **highest cosine over the line's fragments** (the quantity ESCOX
  thresholds), against ESCOX's own skill embeddings;
- the top 3 skills by that score, **ignoring the threshold**. Ties keep ESCOX's skill order.

One difference from the native method, accepted and reported: natively each fragment contributes only its
single best skill, while the top 3 may hold two skills from the same fragment. A line with no fragment
gets no skill (counted as in experiment 18: P@3 is over the skills shown).

**Native output, reported alongside:** `get_skills` at the default **0.6**, and at **0.8** (the value first
assumed): the share of lines with no skill, skills per line, and **P@1 where it returns one**. Its list is
in skill order, not score order, so "its first" is defined as its highest-scoring returned skill. That is
the ranked top 1 whenever the top 1's score is above the threshold, so P@1 needs no extra labels. The
native skills beyond the top 3 are not labelled, and native precision over all returned skills is not
reported.

## 4. Systems compared (top 3 per line, skill groups excluded)

| system | top 3 from |
|---|---|
| `course_lines_rerank` (ours) | experiment 18's stored outputs, variant "bm25 0.1, qwen3-4b" (test: `data/courses/test/eval/top3.json`; dev: `data/courses/2026-11-26_course_lines_eval.key.json`) |
| EC tool (ESCO Open Access Mapping) | the same files, variant "tool": its first 3 distinct non-group concepts from its stored top 5 |
| ESCOX | §3, written to `data/courses/escox/` |

Nothing is rerun for our linker or the EC tool.

## 5. ESCO version and URI matching

Every ESCOX URI is matched by exact URI to this repository's ESCO v1.2.1 skills. An unmatched URI would be
kept in the top 3, labelled with ESCOX's own text for it, and counted and listed in the results (expected:
none, §1). Obsolete URIs: none are possible here, since the sets are identical.

## 6. Labelling: one new blind round

- **Rows.** For each set, the union of the three systems' top 3s as (line, concept) rows, each row once,
  shuffled (seed 19), with opaque ids. The system, rank and score are never shown.
- **Sheet.** As in experiment 18: id, course, line, skill, the **full** ESCO v1.2.1 definition (not
  truncated), "(no ESCO description)" where there is none. Batches of 100.
- **Rater.** Fresh blind Claude subagents, 3 batches each, with the test prompt
  (`data/courses/test/eval/PROMPT_claude.md`) word for word, only `{files}` replaced. On dev, the dev
  course decision ("the course plurilingual-intercultural-education trains teachers; no other course here
  does") replaces the test one, as in experiment 18's dev rounds. The prompt is saved beside the batches.
- **No mixing.** The three systems are compared only on this round's labels. The earlier rounds' labels
  stay as they are and are not merged in. Agreement with the earlier round, on the rows both labelled, and
  the earlier round's rerank and EC numbers, are reported side by side.
- **Order.** Test first. Dev the same way if time allows; otherwise test only, and that is said.

**Not possible unattended, stated as a limitation:** the secondary rater (Gemini web) and the human check.
The round has one rater.

## 7. Metrics

The same counting as experiment 18 (`counts`, `value`): **primary lenient P@3** (right or borderline
counts), over all scored lines of the set; strict P@3 and P@1 alongside.

**Intervals:** 95% percentile bootstrap over courses, 2,000 draws, seed 42, paired, exactly as
experiment 18's `score` draws them. Differences: **rerank − ESCOX** and **EC − ESCOX**, and rerank − EC (for
the comparison with the earlier round). Per-course P@3 and courses won.

**Reading** (fixed now; exploratory, so these describe and don't confirm):
- "ESCOX scores below X" if X − ESCOX is positive with a 95% CI that excludes zero on test; "above" by the
  mirror test; otherwise "no clear difference".
- All results are reported, whatever they show, including ESCOX matching or beating either system.

## 8. Code and files

- `experiments/19_escox.py`: `lines` (writes the input lines), `prep`, `check`, `merge`, `score`, `agree`.
- `experiments/19_escox_run.py`: runs in the ESCOX venv only; writes ESCOX's raw outputs (top 3 with
  scores, fragments, native outputs at 0.6 and 0.8) per set.
- `tests/test_19_escox.py`: the URI matching, the ranking rule and the paired scoring.
- Outputs under `data/courses/escox/`, scores in `results/escox_scores_{set}.csv`.

## Deviations

**12 Dec 2026, before any labelling or scoring.** ESCOX's default skill threshold is **0.6** (`skills_threshold=0.6`
in `esco_skill_extractor/__init__.py`, version 0.1.18), not 0.8 as first assumed. Section 1 already records this. The
native output was run at both 0.6 (the default) and 0.8 (the value first assumed), and both are reported. The primary
metric is unaffected, because it uses ESCOX's top 3 by its own model's score, with no threshold (section 3).
