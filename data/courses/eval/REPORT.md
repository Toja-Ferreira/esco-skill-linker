# Experiment 18: course lines, linker vs the EC's ESCO Open Access Mapping tool

Night of 25–26 Nov 2026, branch `course-lines` (local commits only, nothing pushed).
**Everything here is provisional.** It rests on LLM labels from Claude: the 608 original
Claude-rater rows plus 1,105 new rows labelled by fresh Claude subagents, the same model
family that wrote this code. The Gemini rescore and your 40-row human check are still to come.

## Summary

On the 6 dev courses (123 lines), **the linker with Qwen3-Reranker-4B over the fused top 50
beats the EC tool**:
- lenient P@3 is 0.726 against 0.612, +0.114 [−0.000, +0.193];
- lenient P@1 is 0.837 against 0.715, +0.122 [+0.008, +0.223];
- strict P@3 is 0.347 against 0.271, +0.076 [+0.012, +0.155].

The leave-one-course-out estimate puts it **+0.083 above the tool** and **+0.194 above the
current linker** on lenient P@3. It also improves the occupation benchmark (nDCG@10 +0.029
[+0.018, +0.040]). It needs a GPU: 1.5 s per line.

**Without a reranker the linker does not match the tool.** The best CPU configuration that
doesn't lose on the occupation benchmark (BM25 0.2, name-level 0.2) gains +0.057
[+0.027, +0.085] over the current linker, on all 6 courses. That is +0.054 in the
leave-one-course-out estimate, but still −0.060 [−0.117, +0.006] behind the tool, or −0.057
leaving one course out.

Primary metric throughout: lenient P@3, Claude labels, skill groups excluded. The intervals
come from resampling the **6 courses** (2,000 draws), so they are rough: 6 clusters is very
few for a bootstrap. The tool "without groups" means its first 3 distinct concepts that are
not skill groups, taken from its top 5.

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
| line cleaning | at BM25 0.0–0.4: 0.515 · 0.509 · 0.518 · 0.507 · 0.491 | No gain: P@3 is equal or 0.003–0.009 lower than without cleaning at every weight, though P@1 is +0.02–0.03 higher. **Not adopted.** |
| query prompt | current 0.496 · title: preferred label 0.477 · symmetric similarity (sts) 0.461 | Both worse (sts −0.035 [−0.063, −0.005]). The current code does embed lines with EmbeddingGemma's query prompt (`task: search result \| query: `), and that stays. |
| name-level fusion (raw lines) | BM25 0.0: 0.542 / 0.550 / 0.537 / 0.515 / 0.491; BM25 0.1: 0.553 / 0.556 / 0.542 / 0.526; BM25 0.2: 0.553 / 0.550 / 0.534 / 0.496; BM25 0.3: 0.539 / 0.531 / 0.507; BM25 0.4: 0.491 / 0.493 / 0.477 (name weight 0.2 / 0.4 / 0.6 / 0.8 / 1.0) | A broad plateau at BM25 0.1–0.2 and name weight 0.2–0.4 (0.550–0.556). It falls with a high name weight or BM25 at 0.4. With cleaning the grid is 0.01 lower. |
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
| BM25 0.1, names 0.2 | 0.3704 | 0.2821 | −0.009 [−0.015, −0.004] | −0.010 [−0.016, −0.004] | — |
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
python -m experiments.18_course_lines merge         # claude-new (+ gemini) labels -> fixed evaluation set
python -m experiments.18_course_lines score         # step C, plus the selection rule and leave-one-course-out of step D
python -m experiments.18_course_lines bench "bm25 0.2, names 0.2" "bm25 0.1, qwen3-4b"   # step E
python -m unittest discover tests                   # step F
python -m src.linker --lang en --profile course_lines "Learn the fundamental concepts of electronics."
```

## Morning checklist

1. **Gemini labels.** Open `data/courses/eval/gemini_web/GEMINI_PROMPT.md`. For each
   `chunk_01.csv` … `chunk_06.csv` (1,165 rows: the 1,105 new rows plus 60 rows from the
   original Gemini sheet, shuffled together under opaque ids): paste the prompt, then the chunk,
   into the Gemini web app, and save the answer as `data/courses/eval/gemini_web/out/chunk_NN.csv`.
   Then:
   ```
   python -m experiments.18_course_lines merge-gemini   # validates ids and verdicts, then merges
   python -m experiments.18_course_lines rescore        # Gemini drift check first, then steps C–E with Gemini beside Claude
   ```
   Nothing was found of the prompt used for the original Gemini sheet, so GEMINI_PROMPT.md
   reconstructs it. `rescore` first reports agreement and kappa between the new and the original
   Gemini labels on the 60 hidden rows (results/course_lines_gemini_drift.json). The 608 rows keep
   their original Gemini labels.
2. **Human check.** Fill the `verdict` column of `data/courses/eval/human_check.csv` (60 rows:
   course, line and label only; don't open `human_check.answers.json` first), then run:
   ```
   python -m experiments.18_course_lines human-agree
   ```
   The 60 rows are:
   - 30 where the 4B profile and the tool disagree: 5 per course, 3 from the 4B side and 2 from
     the tool side, each an item Claude called right or borderline that the other system lacks;
   - 10 "claude-wrong" one-sided items Claude labelled wrong, 5 from each system's top 3, spread
     across the courses;
   - 10 of the 4B profile's rank-1 items that the current linker lacks;
   - 10 random rows.

   The script reports your agreement with Claude, and with Gemini after the rescore, for each
   category. It then gives the 4B-vs-tool gap three ways:
   - with Claude's labels;
   - with Claude's right/borderline one-sided items scaled by the share you confirm on each side;
   - the same, plus Claude's wrong one-sided items scaled by the share you would call
     right/borderline.
3. **Final test.** Run new public course pages through the EC tool (needs your Chrome), save them
   in the `data/courses/esco-tool` format, and score the two profiles once. No tuning on them.
4. **Nothing goes into esco-course-agent before its teacher study.**
