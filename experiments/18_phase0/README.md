# Experiment 18, Phase 0: the original scratch diagnostics

These are the original scratch files of the Phase 0 diagnosis on the 6 dev courses: why the
linker lost to the EC's ESCO Open Access Mapping tool on single course lines. They are copied
byte for byte from the session scratchpad where they were written. They have **not been rerun,
cleaned or edited**: the absolute paths, the one-letter names and the missing error handling
are as they were. Copied with their original modification times.

| file | written (UTC) | what it is |
|---|---|---|
| `diag.py` | 25 Nov 2026, 23:54 | For every scored line where both systems have a rank 1: each system's top 3, both raters' verdicts and, for each item, its rank in our fused, BM25, dense and label-level BM25 runs. It also records how a tool label matched ESCO: preferred, alt, hidden or unknown. Run as `python diag.py diag.csv`. |
| `diag.csv` | 25 Nov 2026, 23:55 | Its output: 728 rows, 123 lines (369 of our items, 359 of the tool's). |
| `probe2.py` | 25 Nov 2026, 23:59 | A first probe of name-level fusion (each skill scored by its best-matching label embedding) against the current fusion, scored on the rows that already had labels. It printed its scores and wrote `probe_top3.json`; neither was saved here. |

sha256:

```
e8efa20c8363947a9df7815383b8f71cf4e4ecf43a4fc9aaabb70ecbc845561d  diag.py
66ea8b6995ad77b715858b945a1f3469d2a598d993593751dec1b7cb236ff795  diag.csv
6c3ec6994e156f3fb12f96fe0e2d8798b2f55cd3ec655773a38e8d98ce958c6e  probe2.py
```

## Which code they ran against

Most likely the working tree at **79c5583** ("Add experiment 17"), main's HEAD at the time. The
files are dated about two hours before this branch's first commit (350a354, 26 Nov 02:09 UTC),
and every function they call exists at 79c5583: `SkillLinker`, `first_stage`, `top_n`, `clean`,
`RUN_DEPTH`, `weighted_score_fusion`. That is an inference from dates and APIs. The working tree
may have held uncommitted changes, and nothing records whether it did. The course data they read
(`data/courses/esco-tool/`, `data/courses/labels/2026-11-26_tool_vs_linker*.csv` and the
`.top3.key.json`) were not in git yet. They were first committed in 350a354.

## Rerunning

- `diag.py` needs the repository's processed data, `rank_bm25` and the course files above. Its
  paths are absolute (`/home/toja/esco-skill-linker`).
- `probe2.py` also needs `name_emb.npy` (312 MB, label embeddings) and `name_lab.parquet`, which
  were scratch files and are not committed. The `course_lines` profile's name index
  (`data/embeddings/embeddinggemma_en_names_*.npy`) is built the same way, but it was not checked
  to be identical.

## What diag.csv shows

The checks below were computed from `diag.csv` as it stands. The tool's items are the rows with
`system == "tool"`.

```python
import pandas as pd
d = pd.read_csv("experiments/18_phase0/diag.csv")
t = d[d.system == "tool"]
known = ~t.uri.str.startswith("unknown:")
for r in ("gem", "cla"):                       # Gemini, Claude verdicts
    good = t[known & t[r].isin(["right", "borderline"])]
    print(r, len(good), (good.fused_rank <= 50).sum(), good.fused_rank.median())
print((~known).sum(), t["match"].value_counts().to_dict())
```

- **Ordering, not recall.** Some of the tool's top-3 items are labelled right or borderline and
  resolve to an ESCO skill. Most of them are already near the top of our fused ranking:

  | labels | such items | in our fused top 50 | in our top 10 | median rank |
  |---|---:|---:|---:|---:|
  | Gemini | 167 | 158 | 116 | 4 |
  | Claude | 216 | 198 | 142 | 4 |

- **Skill groups.** 22 of the tool's 359 items resolve to no English ESCO skill (`unknown:`). They
  are skill groups or fields, such as "travel, tourism and leisure".
- **Hidden labels.** Of the tool's labels, 251 matched an ESCO alternative label and 85 a
  preferred label. Only 1 matched a hidden label, and both raters called it wrong.
