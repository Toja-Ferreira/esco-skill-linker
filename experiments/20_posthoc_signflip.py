"""Post hoc (added after the results, at a reviewer's suggestion; not in any plan): on experiment 18's
final test, the per-course difference course_lines_rerank minus the EC tool, and an exact sign-flip test.

    python -m experiments.20_posthoc_signflip   -> results/posthoc_signflip_test.json

Per-course P@3 is computed by experiment 18's own counts() and value() on the committed test labels
(data/courses/test/eval). The test statistic is the mean of the six per-course differences (each course
weighted equally, unlike the pooled P@3 of the paper's table); the two-sided p-value is the share of the
2^6 = 64 sign patterns whose |mean| is at least the observed one. With 6 courses the smallest possible
two-sided p is 2/64.
"""

from __future__ import annotations

import importlib
import itertools
import json

ft = importlib.import_module("experiments.18_final_test")
exp = ft.exp

OURS, TOOL = "bm25 0.1, qwen3-4b", "tool"
OUT = exp.REPO_ROOT / "results" / "posthoc_signflip_test.json"


def sign_flip(diffs: list[float]) -> float:
    obs = abs(sum(diffs) / len(diffs))
    pats = list(itertools.product((1, -1), repeat=len(diffs)))
    hits = sum(abs(sum(s * d for s, d in zip(p, diffs)) / len(diffs)) >= obs - 1e-12 for p in pats)
    return hits / len(pats)


def main() -> None:
    lab = ft.eval_labels()
    top = json.loads(ft.TOP3.read_text(encoding="utf-8"))
    courses = sorted({k.split("|")[0] for k in top[TOOL]})
    out = {"what": "course_lines_rerank minus EC tool, P@3 per course, final test (experiment 18), post hoc",
           "statistic": "mean of per-course differences; exact two-sided sign-flip over 2^n patterns",
           "smallest_possible_p": 2 / 2 ** len(courses), "results": []}
    for rater in ("claude-uniform", "gemini-uniform"):
        for rule in ("lenient", "strict"):
            a, b = exp.counts(top, lab, OURS, rater, rule), exp.counts(top, lab, TOOL, rater, rule)
            per = {c: exp.value(a, [c], "P@3") - exp.value(b, [c], "P@3") for c in courses}
            d = list(per.values())
            out["results"].append({"rater": rater, "rule": rule,
                                   "per_course": {c: round(float(v), 4) for c, v in per.items()},
                                   "positive": int(sum(v > 1e-12 for v in d)), "negative": int(sum(v < -1e-12 for v in d)),
                                   "mean_of_courses": round(float(sum(d) / len(d)), 4),
                                   "pooled_difference": round(float(exp.value(a, courses, "P@3") - exp.value(b, courses, "P@3")), 4),
                                   "p_two_sided": float(sign_flip(d))})
    OUT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


# self-check: all six positive gives the smallest p; a symmetric set gives p = 1
assert sign_flip([1, 2, 3, 4, 5, 6]) == 2 / 64 and sign_flip([1, -1, 2, -2, 3, -3]) == 1.0

if __name__ == "__main__":
    main()
