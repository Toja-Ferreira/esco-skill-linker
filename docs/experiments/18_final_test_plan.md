# Experiment 18: final test plan (pre-registered)

Written on 26 Nov 2026, **before any test page was chosen** and before any system has seen a
test page. It fixes the pages' selection criteria, the systems, the labelling, the metric and the
success criteria. The development results it tests are in
[18_course_lines.md](18_course_lines.md). Any change to this plan after test pages are chosen is
made in a separate, dated commit that says why, and the results report both the original and the
changed analysis.

## 1. Pages

**Criteria**, fixed now:
1. **At least 6** public University of Aveiro course-unit pages, read in English on the
   university's own site.
2. **None from the dev courses' degrees**, and none of the 6 dev course units themselves. The
   dev courses' URLs and degrees are not recorded in this repository, in esco-course-agent or in
   either git history (checked 26 Nov). Before choosing any test page, look up each of the 6 dev
   units on the UA site and record its URL and degree(s) in §6.
3. **At least 4 departments** (or schools) among the test pages.
4. **A mix of page types:** at least 2 outcome-heavy pages (most lines are learning outcomes) and
   at least 2 contents-heavy pages (most lines are topic lists). The page type is judged from the
   page text alone.
5. **Enough text:** the page has an English "Learning outcomes" and "Contents" section with at
   least 5 lines between them. The final count of scored lines is whatever the tool keeps.
6. **Chosen from the page text only.** Pages are picked and recorded before any system is run on
   them: the tool, the linker or an LLM. A page is not replaced after any output exists for it.
   If a page turns out to be unusable (for example, the tool keeps no line), that is recorded,
   and the next page in the pre-recorded reserve list replaces it.

**Process.** Record 6 or more pages plus at least 2 reserves in §6, each with its URL, department,
degree, page type and a one-line reason for picking it. Commit that list before running anything.
The page text goes in `data/courses/test/text/`, in the same format as
`data/courses/text/`.

## 2. The EC tool

Run exactly as on dev (`data/courses/esco-tool/*.json`):
- ESCO Open Access Mapping linking tool, through your Chrome;
- language English, **Top K 15**;
- the tool's own line split and noise marking;
- **top 5 per line stored**, with the tool's version and the run date, in
  `data/courses/test/esco-tool/`.

The dev run used version 1.3.0. If the version differs, record that, and run anyway.

## 3. Systems, frozen

Four systems, at the commit that adds this file. Record that commit's hash in the results.

**Frozen-systems commit: `35512d061d2e748450c2a0f3475ea258d82bfaa4`** ("Final test set frozen
(pre-registration)"). From this point on, `src/`, the profiles, the experiment's scoring and the
labelling prompts don't change.
**Nothing is tuned on the test pages.**

| system | configuration |
|---|---|
| tool | as in §2; without groups, its first 3 distinct non-group concepts from its top 5 (as on dev) |
| current default | `SkillLinker("en")`, no profile |
| `course_lines` | `SkillLinker("en", profile="course_lines")`: BM25 0.2, names 0.4 |
| `course_lines_rerank` | `SkillLinker("en", profile="course_lines_rerank")`: BM25 0.1, Qwen3-Reranker-4B over the top 50 |

Any commit that changes these systems' output (`src/`, the indexes, the model versions) before
the test is complete invalidates it. The test suite's parity and profile tests must pass at the
frozen commit.

Scored lines are the lines the tool keeps (not noise). Each system's top 3 per line, skill
groups excluded, is the primary set. The with-groups runs are made and reported as on dev.

## 4. Labelling

**Rows.** The union of the 4 systems' top 3s, with and without groups, as (line, concept) rows.

**Teacher-training decisions first.** Before any row is labelled, you decide for each test course,
from its page alone, whether it trains teachers. The decisions are recorded in §6 and go into
both raters' prompts the way the dev decision did ("Course decision: …").

**Claude (primary).** Fresh blind Claude subagents with `data/courses/eval/PROMPT_claude.md`
unchanged except for the course decision. Same sheet format as the dev uniform relabel:
- opaque ids;
- course, line, skill, full ESCO definition, "(no ESCO description)" where there is none;
- shuffled, with no system, rank or score shown.

**Gemini (secondary).** Gemini web with `data/courses/eval/gemini_web/GEMINI_PROMPT.md` unchanged
except for the course decision. Same chunks, the same `check-gemini`, and a fresh chat per
chunk. Record the model on offer. If the choice is again only "Auto", record that.

**Human check (60 rows).** Sampled exactly as on dev, with the same split, after the Claude labels exist and before
you see any label, score or Gemini answer:

| category | rows | how |
|---|---:|---|
| disagreement | 30 | rows in exactly one of the 4B profile's and the tool's top 3; spread evenly over the courses (round-robin); 3 from the 4B side for every 2 from the tool side, as on dev |
| 4B rank 1 | 10 | the 4B profile's rank-1 items that the current linker's top 3 lacks |
| Claude-wrong | 10 | one-sided items Claude labelled wrong: 5 from the tool's top 3, 5 from the 4B profile's; round-robin over the courses |
| random | 10 | uniform over all rows |

Shown to you as on dev: course, line, skill and definition only, shuffled. You label with
`python -m experiments.18_course_lines label`. Categories and sources stay in a separate answers
file until you have finished.

## 5. Metrics and success criteria

Fixed now. **Primary:** lenient P@3 (right or borderline counts), skill groups excluded, Claude
labels, over all scored test lines.

**Intervals:** 95% percentile bootstrap over courses (resample the test courses with replacement,
2,000 draws, seed 42), paired, exactly as `score` does on dev.

| claim | holds if |
|---|---|
| **the 4B profile beats the tool** | its P@3 − tool's P@3 is positive with a 95% CI that excludes zero under Claude labels, **and** is positive (point estimate) under Gemini labels |
| **the CPU profile beats the current linker** | the same test: `course_lines` − current |
| **the CPU profile beats the tool** | the same test: `course_lines` − tool |

A claim that fails any part is reported as not supported. "Loses to" is claimed only by the
mirror test: negative with a CI that excludes zero under Claude, and negative under Gemini.

**Reported alongside, without deciding anything:**
- P@1, strict P@3, and all of the above with skill groups;
- 4B profile − current;
- per-course P@3;
- courses won;
- Gemini figures with their own intervals;
- your agreement and kappa with each rater per category;
- the human-corrected gaps, as on dev.

**All results are reported, whatever they show.** That includes the case where a profile does
worse than on dev, or the tool wins.

## 6. Records (filled in before any system runs)

Filled in on 28 Nov 2026, after the test was scored. The decisions themselves were made and
committed before any system ran: the pages and spares in `data/courses/test/SELECTION.md`
(26 Nov), and the teacher-training decision in §7. Nothing below is a new choice. Where a field
was never recorded, it says so.

Dev courses' URLs and degrees. Not recorded. The dev units, like the test units, are exports of
POF's DPUC table, not public pages (§7). They were never looked up on the UA site; instead, the
test pages were chosen by excluding the dev areas by name (`SELECTION.md`, "Selection rule").

| dev course (file in `data/courses/text/`) | URL | degree(s) |
|---|---|---|
| industrial electronics (`industrial-electronics.json`) | not recorded (DPUC export) | not recorded |
| maths and statistics (`maths-and-statistics.json`) | not recorded (DPUC export) | not recorded |
| molecular and cell biology labs (`molecular-cell-biology-labs.json`) | not recorded (DPUC export) | not recorded |
| plurilingual and intercultural education (`plurilingual-intercultural-education.json`) | not recorded (DPUC export) | not recorded |
| programming fundamentals (`programming-fundamentals.json`) | not recorded (DPUC export) | not recorded |
| tourism economics (`tourism-economics.json`, Portuguese title "Introdução à Economia do Turismo") | not recorded (DPUC export) | not recorded |

Test pages, from `data/courses/test/SELECTION.md`. Each is a DPUC export (id, `cod_uc`). Public
pages are provenance only (§7). The department and degree come from the source named in
SELECTION.md, or from the name where none was found.

| # | URL | department | degree | page type | why picked |
|---|---|---|---|---|---|
| 1 | not located (DPUC id 234, `cod_uc` 18050), Fundamentos do Design | ESAN | TeSP Design de Produto (2019-20 course report) | mostly learning outcomes | first row by id in the Design slot |
| 2 | not located (DPUC id 7742, `cod_uc` 47653), Legislação e Administração Urbanística | DCSPT (inferred) | not recorded | mostly topic list | first row by id in the Law slot |
| 3 | https://www.ua.pt/en/uc/6254 (DPUC id 4026, `cod_uc` 41977), Química de Materiais Agro-Florestais | DQ | Engenharia Química (course reports) | mostly learning outcomes | first row by id in the Chemistry slot |
| 4 | https://www.ua.pt/en/uc/15837 (shows code 42464; DPUC id 2594, `cod_uc` 41274), Metodologias de Avaliação em Fisioterapia | ESSUA | Licenciatura em Fisioterapia | mostly topic list | Health slot, the next row after *Linguística Clínica* was swapped out on review (too close to language education) |
| 5 | not located (DPUC id 4146, `cod_uc` 42026), História da Arquitetura, das Estruturas e Técnicas Construtivas | DECivil (inferred) | not recorded | mostly learning outcomes | first row by id in the History slot |
| 6 | https://www.ua.pt/en/uc/14487 (DPUC id 3424, `cod_uc` 41680), Energia nos Edifícios | DEM | Mestrado em Engenharia Mecânica | mostly topic list | first row by id in the Civil engineering slot; the closest neighbour to dev (energy), kept as a different area (buildings) |
| reserve 1 | not located (DPUC id 3557, `cod_uc` 41732), Gestão de Competências Pessoais e Interpessoais para as Empresas e Organizações | DEGEIT (inferred) | not recorded | mostly learning outcomes | first row by id in the Management slot |
| reserve 2 | https://www.ua.pt/en/uc/5603 (DPUC id 11096, `cod_uc` 40131), Psicologia Relacional | ESSUA | Enfermagem and Fisioterapia plans | mostly topic list | Psychology slot, the next row after *Psicologia da Educação II* was swapped out on review (teacher-education-adjacent) |

The reserves were not used: the 6 main units gave 108 non-noise lines, above the 90-line rule
(`data/courses/test/esco-tool/LOG.md`, 27 Nov).

Teacher-training decisions (from each page, before labelling):

| course | trains teachers? | reason |
|---|---|---|
| Fundamentos do Design | no | one decision for the whole set, from the course names, before any system ran (§7) |
| Legislação e Administração Urbanística | no | as above |
| Química de Materiais Agro-Florestais | no | as above |
| Metodologias de Avaliação em Fisioterapia | no | as above |
| História da Arquitetura, das Estruturas e Técnicas Construtivas | no | as above |
| Energia nos Edifícios | no | as above |

Both raters' prompts carried "Course decision: None of these courses trains teachers."

Frozen commit: `35512d061d2e748450c2a0f3475ea258d82bfaa4`

## 7. Pre-run decisions for the chosen set (26 Nov 2026)

The test pages are the 8 units in `data/courses/test/`: 6 main units and 2 spares. Their
selection rule, spares rule, public check and file hashes are in
`data/courses/test/SELECTION.md`. These decisions were fixed before any system saw the files:

- **Line-count rule:** "If the main 6 courses yield fewer than 90 non-noise lines after the EC
  tool's split, both spares are added. Decided by line count only, counted before any candidate
  is looked at."
- **Teacher training:** "None of the test courses trains teachers" (decided from course names;
  applies to all 8, spares included). This replaces the per-course decisions of §4 and §6 for
  this set.
- **Departments** are listed in SELECTION.md, with their sources. The 6 main units span at least
  5 departments or schools. "Energia nos Edifícios" is the closest neighbour to dev (energy). It
  is kept because it is a different subject area (buildings).
- **Public pages are not a criterion.** The dev courses were also exported from POF's DPUC
  table, not taken from public pages. The EC tool only sees the pasted text, so whether a
  public page exists doesn't affect the test. So §1's "public" and "read on the university's
  own site" don't apply, and the spares rule no longer has "POF page not public". Spares come in
  only if a main unit's English text is missing or mostly Portuguese, if it has fewer than 3
  content lines, or under the line-count rule. The main 6 are unchanged. The public pages found
  are listed in SELECTION.md as provenance only. Decided 26 Nov 2026, before any system saw the
  files.
- **Metodologias de Avaliação em Fisioterapia:** the 41274 export is used. The public page found
  shows code 42464, probably a later recoding. Provenance only.
- **Publication:** whether real course texts may be published is an open question. That covers
  the test files and the dev files. The branch is not pushed until it is resolved.
- **EC tool input:** `data/courses/test/text/<slug>.txt`, in the format reconstructed from the dev
  runs: each section heading on its own line, followed by that section's text.

## 8. Limitation recorded before the systems run (27 Nov 2026)

- **EC tool version:** the test runs used ESCO Open Access Mapping **v1.3.1**, as the tool's footer
  showed on 26 and 27 Nov. The dev runs (25 Nov) recorded **v1.3.0**. The tool's split, noise
  marking and suggestions may differ between versions, so the tool on test is not exactly the
  tool on dev. The planned optional check: rerun the 6 dev texts on v1.3.1, without labelling,
  and report the share of lines whose top 3 is unchanged. It is done only if the tool is
  responsive, and it doesn't hold up the rest.
- **Result of the optional check (27 Nov):** 5 of the 6 dev texts completed on v1.3.1 (tourism
  economics hit a server timeout and was not retried). Every compared non-noise line, 102 of
  102, has an identical top 3, and its top 5 is identical too. Details are in
  `data/courses/test/esco-tool/LOG.md`.
