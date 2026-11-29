# Gemini web labelling: step by step

All paths are relative to the repo root, `/home/toja/esco-skill-linker`.
In Windows, the repo is `\\wsl.localhost\Ubuntu\home\toja\esco-skill-linker`.
Run every command in a WSL terminal, from the repo root.

**Do the human check first** (`.venv/bin/python -m experiments.18_course_lines label`).
Gemini's answers are verdicts for rows of the same evaluation set, so reading
them first could bias your own labels. If you must do Gemini first, don't read
its verdicts; only look at an answer to fix its format.

## 1. Files, in order

Use these 9 chunks in this order. Pair each one with the prompt in
`data/courses/eval/gemini_web/GEMINI_PROMPT.md`.

| # | Chunk (input) | Rows |
|---|---|---|
| 1 | `data/courses/eval/gemini_web/chunk_01.csv` | 200 |
| 2 | `data/courses/eval/gemini_web/chunk_02.csv` | 200 |
| 3 | `data/courses/eval/gemini_web/chunk_03.csv` | 200 |
| 4 | `data/courses/eval/gemini_web/chunk_04.csv` | 200 |
| 5 | `data/courses/eval/gemini_web/chunk_05.csv` | 200 |
| 6 | `data/courses/eval/gemini_web/chunk_06.csv` | 200 |
| 7 | `data/courses/eval/gemini_web/chunk_07.csv` | 200 |
| 8 | `data/courses/eval/gemini_web/chunk_08.csv` | 200 |
| 9 | `data/courses/eval/gemini_web/chunk_09.csv` | 113 |

The 1,713 rows are every row of the evaluation set: the original 608 and the
1,105 new ones, shuffled together. A definition reads `(no ESCO description)`
when ESCO has none.

**Paste as text; don't upload the file.** A pasted chunk is read in full,
while an uploaded file may be summarised or partly skipped.

**One message holds two parts:**

1. The prompt: in `GEMINI_PROMPT.md`, everything between the two `---` lines.
   That runs from "You are labelling candidate ESCO skills…" through "…verdict
   is one of right, borderline, wrong." Don't include the `---` lines or the
   heading above them.
2. A blank line, then the whole chunk file, header line (`id,course,line,skill,definition`)
   included.

To copy, open the file in Windows Notepad from
`\\wsl.localhost\Ubuntu\home\toja\esco-skill-linker\data\courses\eval\gemini_web\`,
then press Ctrl+A, Ctrl+C. (Avoid `cat … | clip.exe`: it can garble
non-ASCII characters such as `•`.)

## 2. In Gemini

- **Start a new chat for every chunk.** Don't use a Gem, don't attach other
  files, and turn off extensions/apps if they're on.
- **Model:** if there is a choice, pick the model and mode you used for the
  original 608 Gemini labels; the drift check in `rescore` measures how well
  this run reproduces them. If you don't remember, pick the strongest model on
  offer (a "Pro" or thinking model, not "Flash" or "Fast"). Use the same model
  for all 9 chunks. Write its name in a one-line file:
  `data/courses/eval/gemini_web/out/MODEL.txt`.
- **Answer stops early** (fewer rows than the chunk has): reply in the same chat
  with exactly:
  `Continue from the row after <last id it gave>, same format, without the header line.`
  Append the new lines to the same output file. If it still doesn't finish,
  start a new chat with the same chunk and replace the whole output file.
- **Commentary** (text before or after the CSV, such as "Here are the labels:"): delete
  those lines before saving. Keep only the header `id,verdict` and the
  `uNNNN,verdict` lines. A ```` ``` ```` or ```` ```csv ```` fence around the CSV is
  fine; it is stripped automatically. If Gemini uses a code block, its copy
  button gives the cleanest text.
- **Row order** doesn't matter; each id must appear exactly once.
- **Anything else wrong** (it relabels the rows, changes ids, or refuses):
  start a new chat with the same chunk.

## 3. The answer format

Plain CSV:

- a header line `id,verdict`;
- then exactly one line per row of the chunk;
- the id copied exactly as `u` plus 4 digits;
- the verdict is exactly one of `right`, `borderline`, `wrong`;
- no spaces and no quotes.

A correct answer for a 3-row chunk:

```
id,verdict
u0001,right
u0002,wrong
u0003,borderline
```

## 4. Where to save each answer

| Chunk | Save the answer as |
|---|---|
| `chunk_01.csv` | `data/courses/eval/gemini_web/out/chunk_01.csv` |
| `chunk_02.csv` | `data/courses/eval/gemini_web/out/chunk_02.csv` |
| `chunk_03.csv` | `data/courses/eval/gemini_web/out/chunk_03.csv` |
| `chunk_04.csv` | `data/courses/eval/gemini_web/out/chunk_04.csv` |
| `chunk_05.csv` | `data/courses/eval/gemini_web/out/chunk_05.csv` |
| `chunk_06.csv` | `data/courses/eval/gemini_web/out/chunk_06.csv` |
| `chunk_07.csv` | `data/courses/eval/gemini_web/out/chunk_07.csv` |
| `chunk_08.csv` | `data/courses/eval/gemini_web/out/chunk_08.csv` |
| `chunk_09.csv` | `data/courses/eval/gemini_web/out/chunk_09.csv` |

Save as plain text, UTF-8, with the name ending in `.csv`. In Notepad:

1. Choose File > Save As.
2. Set "Save as type" to "All files (\*.\*)", so it doesn't add `.txt`.
3. Set Encoding to "UTF-8".
4. Save in the `out` folder.

Or in the terminal, with `nano data/courses/eval/gemini_web/out/chunk_01.csv`:

1. Paste with a right-click.
2. Press Ctrl+O, then Enter, to save.
3. Press Ctrl+X to quit.

## 5. Check each answer right after saving it

```
.venv/bin/python -m experiments.18_course_lines check-gemini data/courses/eval/gemini_web/out/chunk_01.csv
```

Change `01` to the chunk's number each time.

A good answer prints:

```
chunk_01.csv: OK, 200 of 200 rows, all ids, valid verdicts
```

Otherwise it prints one line per problem and exits with an error. The
problems it reports:

- the row count, if it is wrong;
- missing ids;
- extra ids or lines (leftover commentary shows up here);
- duplicated ids;
- rows with an invalid verdict.

Each problem line names up to 5 example ids. Fix the file (section 2) and run
the check again until it prints `OK`.

## 6. After all 9 chunks print OK

Run these in order. The GPU should be free, so close anything else using it.

```
.venv/bin/python -m experiments.18_course_lines merge-gemini 2>&1 | tee data/courses/eval/merge_gemini.out
.venv/bin/python -m experiments.18_course_lines rescore 2>&1 | tee data/courses/eval/rescore.out
.venv/bin/python -m experiments.18_course_lines human-agree 2>&1 | tee data/courses/eval/human_agree.out
```

- **`merge-gemini`** checks all 9 answers again; if any check fails, it
  refuses and changes nothing. It then rewrites each `out/chunk_NN.csv` in clean
  form and writes Gemini's labels into the `gemini-uniform` column of the
  evaluation set. The original 608 Gemini labels stay in `gemini-orig`, for
  reference only; the merge stops with an error if they changed.
- **`rescore`** prints the drift check first (this run against the original
  Gemini labels on the 608 rows), then the scores and the
  selection with Claude's and Gemini's labels, then benchmarks the selected
  variants. If Gemini selects a variant that hasn't been benchmarked yet, this
  runs on the GPU and can take up to about an hour.
- **`human-agree`**: run it only after all 60 human-check rows are labelled.

Send back these files, or just tell me they're done and I'll read them:

- `data/courses/eval/merge_gemini.out`
- `data/courses/eval/rescore.out`
- `data/courses/eval/human_agree.out`
- `results/course_lines_gemini_drift.json`
- `results/course_lines_scores_gemini.csv`
- `results/course_lines_selection_gemini.json`
- `results/course_lines_bench_test.csv`
- `data/courses/eval/gemini_web/out/MODEL.txt`

## 7. Don't open these until your human check is finished

They hold LLM verdicts, or show which system ranked which item:

- `data/courses/eval/human_check.answers.json`: each human-check row's category
  and source.
- `data/courses/eval/uniform.key.json`: maps the `u` ids to rows.
- `data/courses/2026-11-26_course_lines_eval.csv` and `data/courses/2026-11-26_course_lines_eval.key.json`.
- Everything in `data/courses/labels/`.
- `data/courses/eval/claude_uniform/*.labels.csv`, `data/courses/eval/claude_batches/*.labels.csv`,
  `data/courses/eval/claude_batches_answers/` and `data/courses/eval/claude_recheck/`.
- `data/courses/eval/conditions_*.out`.
- `data/courses/eval/variants_top3.json`, `data/courses/eval/REPORT.md` and
  `data/courses/eval/NIGHT_LOG.md`.
- `results/course_lines_*`.
- Gemini's answers in `data/courses/eval/gemini_web/out/`: look at them only to
  fix their format.

**Don't run** `human-check`, `uniform-prep` or `label-prep`. They rebuild and
overwrite the human-check sheet, the chunks, and their keys.
