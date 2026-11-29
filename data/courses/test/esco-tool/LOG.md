# EC tool runs, final test: log

Dev method (esco-course-agent `docs/findings.md`, 25–26 Nov): ESCO Open Access Mapping web UI,
English, Top K 15, the tool's own split, one run per course, results copied by hand. Top 5 per
line kept. Format of `data/courses/esco-tool/*.json`: `json.dumps(indent=1, ensure_ascii=False)`,
no trailing newline; keys course, tool, url, settings, kept, run, lines[{line, noise,
candidates[{label, type}]}]; noise lines have no candidates.

## 26 Nov 2026, around 19:20 (WET)

- Tool version shown in the footer: **Open Access Mapping v1.3.1** (last update 24/07/2026),
  ESCO v1.2.1. The dev runs recorded 1.3.0. Different version: recorded, and running anyway (§2 of
  the plan).
- fundamentos-do-design: text pasted from `text/fundamentos-do-design.txt` (sha256 checked in the
  page: matches). Language English, Top K 15 (the default).
- Submit was clicked 3 times. The first two clicks sent no request, and screenshots of the tab
  timed out. The third ran: 1 split request, then a map and a noise request per line, all 201.
  Result: 11 lines, 2 marked "NOISE DETECTED" (the two headings), each other line with 15
  suggestions.
- **Odd:** reading the page structure to find the result layout showed this unit's suggested
  labels to the courier before the line count. The line-count rule depends on line counts only,
  so the decision isn't affected. For the remaining units, counts were to be read first and the
  results copied without being displayed.
- Open issue: the page doesn't show each suggestion's type (knowledge / skill-competence) as
  text. The type is probably shown by the styling of `span.skill_style` (not yet checked).
  The tool's own "Download" button is another source (a file download needs your approval).
- Stopped there (usage limit) without saving; the tab was closed.

## 26 Nov 2026, from about 19:45 (WET), resumed

Method from here on, per unit:
1. A new tab, and the text pasted from the clipboard. The pasted text is checked by sha256
   against the `.txt`. English and Top K 15 are checked before Submit.
2. Submit is clicked once, after the paste (the button is disabled until text is entered, which
   explains the earlier dead clicks). The run is followed through its network requests: one split,
   then a map and a noise request per line.
3. The result is read in the page: each line from its accordion `<summary>`; the noise flag from
   "NOISE DETECTED"; the top 5 suggestions in the order shown. The type comes from the badge, "K"
   for knowledge and "S" for skill/competence, which matches the dev types.
4. The JSON is copied through the clipboard to disk, so the suggestions are not displayed to the
   courier. Only counts and checks are printed: the joined lines equal the input ignoring
   whitespace, 15 suggestions shown per line, 5 kept.
5. The tab is closed.

| unit | time | lines | noise | notes |
|---|---|---:|---:|---|
| fundamentos-do-design | 19:50 | 11 | 2 | rerun: the earlier run's result was not saved. The 2 noise lines are the headings. |
| legislacao-e-administracao-urbanistica | 19:57 | | | attempt 1 failed: a noise request returned HTTP 500 after 4 lines, and the page hung with its spinner on; nothing saved, tab closed; retried in a new tab |
| legislacao-e-administracao-urbanistica | 20:01 | | | attempt 2 failed: after 9 lines, the noise request for line 10 timed out (60 s, no response), and the page hung with its spinner on; nothing saved, tab closed |
| legislacao-e-administracao-urbanistica | 20:04 | | | attempt 3 failed: the first map request returned HTTP 500 right after the split; no lines rendered; tab closed. **Stopped: 3 server failures in a row (500, timeout, 500), waiting for the user.** |
| legislacao-e-administracao-urbanistica | 20:15 | | | attempt 4 (retry asked by the user) failed the same way as attempt 3: the first map request returned HTTP 500 right after the split; nothing rendered; tab closed |
| quimica-de-materiais-agro-florestais | 20:22 | | | failed like Legislação attempts 3–4: the first map request returned HTTP 500 right after the split; nothing rendered; tab closed |

**Diagnosis (20:23).** The failure is on the tool's side, not in the texts. In every unit the first
line sent for mapping is the heading "Learning outcomes". That exact line mapped fine for
Fundamentos at 19:50, and it now returns HTTP 500 for two different units. Earlier, Legislação
also failed part-way (a 500 after 4 lines, a timeout at line 10). The mapping service has been
failing or unstable since about 19:57. Runs paused; the other 3 main units have not been
submitted.

## 27 Nov 2026 (WET), the tool is back

You reported the tool working again. Footer still: Open Access Mapping v1.3.1. Each unit was run
once with the method above, and `run` is set to the actual date (2026-11-27).

| unit | time | lines | noise | notes |
|---|---|---:|---:|---|
| legislacao-e-administracao-urbanistica | 08:48 | 18 | 2 | attempt 5, the first to complete (attempts 1–4 on 26 Nov failed on the server side, above); the 2 noise lines are the headings |
| quimica-de-materiais-agro-florestais | 08:52 | | | **discarded:** something else overwrote the shared Windows clipboard between the copy and the paste. The tool got a 659-character card ("SKILL: use object-oriented programming / ESCO definition: …", with a dev programming line) instead of Química. The hash check caught it, but Submit had been batched after the check, so the card was submitted. Nothing saved, tab closed. From now on Submit is a separate step, run only after the hash matches. |
| quimica-de-materiais-agro-florestais | 08:56 | 19 | 5 | retry after the discarded run; hash matched. Noise: the 2 headings and 3 short content lines ("This discipline aims:", a 45-character line and "1.4. Extractives.") |
| metodologias-de-avaliacao-em-fisioterapia | 09:00 | 32 | 3 | hash matched. Noise: the 2 headings and "Gait patterns" |
| historia-da-arquitetura-das-estruturas-e-tecnicas-construtivas | 09:04 | 15 | 4 | hash matched. Noise: "Learning outcomes", "Contents\nCHAP I" (the tool kept the heading and the first chapter label as one line, with the newline inside; saved as shown), "CHAP II", "CHAP III" |
| energia-nos-edificios | 09:09 | 33 | 4 | hash matched. Noise: the 2 headings, a 61-character line and "5. Specific charges / consumption" |

## Line-count rule (§7), 27 Nov 2026, 09:10

Non-noise lines over the 6 main units, counted from the saved files without looking at any
candidate:

| unit | lines | noise | non-noise |
|---|---:|---:|---:|
| fundamentos-do-design | 11 | 2 | 9 |
| legislacao-e-administracao-urbanistica | 18 | 2 | 16 |
| quimica-de-materiais-agro-florestais | 19 | 5 | 14 |
| metodologias-de-avaliacao-em-fisioterapia | 32 | 3 | 29 |
| historia-da-arquitetura-das-estruturas-e-tecnicas-construtivas | 15 | 4 | 11 |
| energia-nos-edificios | 33 | 4 | 29 |
| **total** | **128** | **20** | **108** |

**Decision: 108 ≥ 90, so the spares are not added.** The 2 spares were not run.

Validation against the dev format (`data/courses/esco-tool/*.json`):
- same keys in the same order;
- same `json.dumps(indent=1, ensure_ascii=False)` layout;
- the tool's lines, joined, reproduce the input text ignoring whitespace;
- 5 candidates on every non-noise line (the tool showed 15 on each) and none on noise lines;
- types are "knowledge" or "skill/competence".

All 6 pass. Fundamentos ran on 26 Nov and the other 5 on 27 Nov, all with tool version 1.3.1.

## Limitation (recorded 27 Nov 2026, before the systems run)

EC tool **v1.3.1** on the test set against **v1.3.0** on dev. See §8 of the plan, which also
describes the optional check on the 6 dev texts.

## Optional check: the 6 dev texts on v1.3.1 (27 Nov 2026, 09:20–09:45)

Inputs: the dev course texts in the same format (`dev_rerun_v1.3.1/text/`); results in
`dev_rerun_v1.3.1/*.json`. These are dev data only, with no labelling.

- Industrial electronics, maths and statistics, molecular and cell biology, plurilingual
  education and programming completed.
- **Tourism economics did not complete:** its noise request timed out after 60 s and the page
  hung. That is the same server failure as on 26 Nov. The check is optional, so it was stopped
  there and not retried.

| course | lines v1.3.0 / v1.3.1 | same line text | same noise flag | non-noise lines compared | top 3 identical |
|---|---|---:|---:|---:|---:|
| industrial-electronics | 28 / 28 | 28 | 28 | 24 | 24 |
| maths-and-statistics | 32 / 32 | 30 | 30 | 20 | 20 |
| molecular-cell-biology-labs | 20 / 20 | 20 | 20 | 18 | 18 |
| plurilingual-intercultural-education | 17 / 17 | 17 | 17 | 15 | 15 |
| programming-fundamentals | 28 / 28 | 28 | 28 | 25 | 25 |
| **total** | 125 / 125 | 123 | 123 | 102 | **102 (1.000)** |

**Every compared line has the same top 3 (labels and order); the top 5 is identical too.** The 2
maths lines with different text are the ones around the "/" in the dev file. That "/" was not
reproduced on v1.3.1: the tool's lines join back exactly to the input. So it was most likely an
artefact of copying the dev result by hand. On this evidence, v1.3.1 behaves like v1.3.0 on these
texts.
