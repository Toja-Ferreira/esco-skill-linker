# Gemini web labelling, final test: step by step

All paths are relative to the repo root, `/home/toja/esco-skill-linker`.
In Windows, the repo is `\\wsl.localhost\Ubuntu\home\toja\esco-skill-linker`.
Run every command in a WSL terminal, from the repo root.

**Do the human check first** if you can. Gemini's answers are verdicts for the same rows, so reading
them first could bias your own labels. If Gemini goes first, look at an answer only to fix its
format.

## 1. Files, in order

5 chunks, each paired with the prompt in `data/courses/test/eval/gemini_web/GEMINI_PROMPT.md`
(everything between its two `---` lines, from "You are labelling candidate ESCO skills…" to "…one
of right, borderline, wrong."):

| # | Chunk (input) | Rows | Save the answer as |
|---|---|---:|---|
| 1 | `data/courses/test/eval/gemini_web/chunk_01.csv` | 200 | `data/courses/test/eval/gemini_web/out/chunk_01.csv` |
| 2 | `data/courses/test/eval/gemini_web/chunk_02.csv` | 200 | `data/courses/test/eval/gemini_web/out/chunk_02.csv` |
| 3 | `data/courses/test/eval/gemini_web/chunk_03.csv` | 200 | `data/courses/test/eval/gemini_web/out/chunk_03.csv` |
| 4 | `data/courses/test/eval/gemini_web/chunk_04.csv` | 200 | `data/courses/test/eval/gemini_web/out/chunk_04.csv` |
| 5 | `data/courses/test/eval/gemini_web/chunk_05.csv` | 29 | `data/courses/test/eval/gemini_web/out/chunk_05.csv` |

The 829 rows are every row of the test pool, shuffled. The prompt is dev's
(`data/courses/eval/gemini_web/GEMINI_PROMPT.md`) with the test set's course decision:
"Course decision: None of these courses trains teachers."

## 2. In Gemini (as on dev)

- **A new chat for every chunk.** No Gem, no other files, extensions and apps off.
- **Model:** the strongest one on offer. On dev only "Auto" was available. Use the same model for
  all 5 chunks and write its name in `data/courses/test/eval/gemini_web/out/MODEL.txt`.
- **Paste the prompt as text and attach the chunk file.** The input box cuts pasted text at about
  32,000 characters, which is less than a chunk; that's why dev attached the file too.
- **Answer stops early:** reply in the same chat with
  `Continue from the row after <last id it gave>, same format, without the header line.`, and
  append the new lines.
- **Commentary or code:** keep only the header `id,verdict` and the `tNNNN,verdict` lines. On dev,
  Gemini sometimes printed code and its output before the CSV; keep only the final CSV.
- **Anything else wrong** (relabelled rows, changed ids, a refusal): start a new chat with the
  same chunk.

## 3. The answer format

A header line `id,verdict`, then exactly one line per row. Each id is copied exactly (`t` plus 4
digits), and each verdict is exactly `right`, `borderline` or `wrong`. No spaces, no quotes.

## 4. Check each answer right after saving it

```
.venv/bin/python -m experiments.18_final_test check-gemini data/courses/test/eval/gemini_web/out/chunk_01.csv
```

A good answer prints `chunk_01.csv: OK, 200 of 200 rows, all ids, valid verdicts`. Otherwise it
lists the problems. Fix the file and check again. `python -m experiments.18_final_test check` checks
everything saved so far, Claude's and Gemini's.

## 5. Don't open these until your human check is finished

- `data/courses/test/eval/pool.key.json` and `top3.json`: which system ranked which row.
- `data/courses/test/eval/claude/*.labels.csv`: Claude's verdicts.
- `data/courses/test/eval/human_check.answers.json`: each human-check row's category and source.
- `data/courses/test/eval/test_eval.csv`, once it exists.
- Gemini's answers in `out/`: look at them only to fix their format.
