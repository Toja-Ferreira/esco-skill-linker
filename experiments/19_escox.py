"""Experiment 19: ESCOX as an external baseline on course lines (docs/experiments/19_escox_plan.md).

Experiment 18's lines, sheets, rater prompt and counting are reused unchanged; ESCOX's raw outputs come
from experiments/19_escox_run.py, run in ESCOX's own venv.

    python -m experiments.19_escox lines SET      # the input lines -> data/courses/escox/SET_lines.json
    (ESCOX venv) python experiments/19_escox_run.py SET
    python -m experiments.19_escox prep SET       # one blind pool of the 3 systems' top 3s -> batches, key, prompt
    python -m experiments.19_escox check SET      # saved Claude answers
    python -m experiments.19_escox merge SET      # -> data/courses/escox/SET/labels.csv
    python -m experiments.19_escox score SET      # -> results/escox_scores_SET.csv, results/escox_native_SET.json
    python -m experiments.19_escox agree SET      # this round vs the earlier one -> results/escox_agreement_SET.json
    python -m experiments.19_escox subset SET     # top 1s on the lines where ESCOX returns a skill -> results/escox_subset_SET.*

SET is test (primary) or dev.
"""

from __future__ import annotations

import argparse
import csv
import importlib
import json
import random

import numpy as np
import pandas as pd

exp = importlib.import_module("experiments.18_course_lines")
final = importlib.import_module("experiments.18_final_test")

OUT = exp.D / "escox"
RATER = "claude-escox"                  # this round's label; never mixed with the earlier rounds'
SYSTEMS = {"rerank": "bm25 0.1, qwen3-4b", "tool": "tool"}     # experiment 18's variant names
ESCOX = "escox"
ORDER = ["rerank", "tool", ESCOX]
DIFFS = [("rerank", ESCOX), ("tool", ESCOX), ("rerank", "tool")]
STORED = {"test": final.TOP3, "dev": exp.EVAL_KEY}                       # experiment 18's top 3s
EARLIER = {"test": final.EVAL, "dev": exp.EVAL}                          # earlier rounds' labels
DECISION = {"test": final.DECISION, "dev": exp.TEACHERS}
PREFIX = {"test": "x", "dev": "y"}
SEED = 19


def lines_of(which: str) -> list[dict]:
    return final.tool_lines() if which == "test" else exp.tool_lines()


def match_uri(uri: str, known: set[str]) -> str:
    """ESCOX's URI as one of this repository's ESCO v1.2.1 concepts, matched exactly; else marked."""
    return uri if uri in known else f"unmatched:{uri}"


def systems(which: str, known: set[str]) -> dict[str, dict[str, list[str]]]:
    """System -> "course|line" -> top 3 URIs: ours and the EC tool from experiment 18's stored outputs,
    ESCOX from its raw output."""
    stored = json.loads(STORED[which].read_text(encoding="utf-8"))
    raw = json.loads((OUT / f"{which}_escox.json").read_text(encoding="utf-8"))["lines"]
    keys = [f"{ln['course']}|{ln['line']}" for ln in lines_of(which)]
    top = {name: {k: stored[v][k] for k in keys} for name, v in SYSTEMS.items()}
    top[ESCOX] = {k: [match_uri(u, known) for u, _ in raw[k]["top3"]] for k in keys}
    return top


def known_concepts() -> set[str]:
    return set(exp.concept_info())


def lines(a) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    got = [{"course": ln["course"], "line": ln["line"], "text": ln["text"]} for ln in lines_of(a.set)]
    (OUT / f"{a.set}_lines.json").write_text(json.dumps(got, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{a.set}: {len(got)} lines, {len({x['course'] for x in got})} courses")


def folder(which: str):
    return OUT / which / "claude"


def prep(a) -> None:
    """Every (line, concept) in any system's top 3 once, opaque ids, shuffled; the sheet columns of
    experiment 18 with the full definition; batches of 100; the key and the prompt outside the batches."""
    d = folder(a.set)
    if any(d.glob("batch_*.labels.csv")):
        raise SystemExit("answers are already saved; move them away first")
    info = exp.concept_info()
    escox_text = pd.read_csv(a.escox_skills).set_index("id")["description"].to_dict() if a.escox_skills else {}
    top = systems(a.set, set(info))
    text = {f"{ln['course']}|{ln['line']}": ln["text"] for ln in lines_of(a.set)}
    pooled = sorted({(k, u) for v in top.values() for k, us in v.items() for u in us})
    rows = []
    for k, u in pooled:
        c, i = k.split("|")
        if u.startswith("unmatched:"):
            raw = u.removeprefix("unmatched:")
            name, desc = raw, escox_text.get(raw, "")
        else:
            name, desc, _ = info[u]
        rows.append({"course": c, "line": text[k], "skill": name,
                     "definition": (desc or "").strip() or exp.NO_DESC, "_key": [c, int(i), u]})
    random.Random(SEED).shuffle(rows)
    key = {}
    for n, r in enumerate(rows, 1):
        r["id"] = f"{PREFIX[a.set]}{n:04d}"
        key[r["id"]] = dict(zip(("course", "line", "skill_id"), r.pop("_key")))
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("batch_[0-9][0-9].csv"):
        f.unlink()
    cols = ["id", "course", "line", "skill", "definition"]
    for b in range(0, len(rows), exp.UNIFORM_BATCH):
        pd.DataFrame(rows[b:b + exp.UNIFORM_BATCH], columns=cols).to_csv(
            d / f"batch_{b // exp.UNIFORM_BATCH + 1:02d}.csv", index=False)
    (OUT / a.set / "pool.key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    task = exp.CLAUDE_TASK.replace(exp.RULE_TEXT, exp.RULE_TEXT + DECISION[a.set])
    assert task != exp.CLAUDE_TASK
    if a.set == "test":                       # the test prompt word for word (experiment 18)
        saved = final.CLAUDE_PROMPT.read_text(encoding="utf-8").split("---\n")[1]
        assert saved == task, "the test prompt differs from experiment 18's"
    batches = sorted(d.glob("batch_[0-9][0-9].csv"))
    groups = [batches[x:x + 3] for x in range(0, len(batches), 3)]
    (OUT / a.set / "PROMPT_claude.md").write_text(
        f"# Prompt given to each Claude subagent (experiment 19, {a.set})\n\n"
        "Verbatim; each subagent got it with `{files}` replaced by its own batch files.\n\n---\n" + task
        + "---\n\n| Subagent | `{files}` |\n|---|---|\n"
        + "".join(f"| {n} | {', '.join(str(f) for f in g)} |\n" for n, g in enumerate(groups, 1)),
        encoding="utf-8")
    per = {s: sum(len(v) for v in top[s].values()) for s in top}
    print(f"prep {a.set}: {len(rows)} rows ({per}) -> {len(batches)} batches, {len(groups)} subagents")


def outputs(which: str):
    return [(f, f.with_name(f.stem + ".labels.csv")) for f in sorted(folder(which).glob("batch_[0-9][0-9].csv"))]


def check(a) -> None:
    done = [(s, o) for s, o in outputs(a.set) if o.exists()]
    errors = [e for s, o in done for e in exp.check_answer(s, o)]
    print(f"{a.set}: {len(done)} of {len(outputs(a.set))} answers saved; "
          + ("; ".join(errors) if errors else "all saved answers OK"))
    if errors:
        raise SystemExit(1)


def merge(a) -> None:
    key = json.loads((OUT / a.set / "pool.key.json").read_text(encoding="utf-8"))
    got = {}
    for sheet, out in outputs(a.set):
        bad = exp.check_answer(sheet, out)
        if bad:
            raise SystemExit("\n".join(bad))
        for r in exp.gemini_answer(out):
            got[r["id"].strip()] = r["verdict"].strip().lower()
    info = exp.concept_info()
    with open(OUT / a.set / "labels.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "course", "line", "skill_id", "skill", RATER])
        for i, k in sorted(key.items(), key=lambda x: (x[1]["course"], x[1]["line"], x[1]["skill_id"])):
            w.writerow([i, k["course"], k["line"], k["skill_id"], info.get(k["skill_id"], (k["skill_id"],))[0],
                        got[i]])
    print(f"merge {a.set}: {len(got)} labels -> {OUT / a.set / 'labels.csv'}")


def round_labels(which: str) -> dict[tuple, dict]:
    return {(r["course"], int(r["line"]), r["skill_id"]): {RATER: r[RATER]}
            for r in exp.read_sheet(OUT / which / "labels.csv")}


def draws(courses: list[str]) -> list[list[str]]:
    """Experiment 18's draws: 2,000 resamples of the courses, seed 42."""
    rng = np.random.default_rng(42)
    return [list(rng.choice(courses, len(courses))) for _ in range(2000)]


def table(top: dict, lab: dict, rater: str) -> list[dict]:
    """Each system's P@1 and P@3 (lenient, strict) with 95% CIs, and the paired differences."""
    courses = sorted({k.split("|")[0] for k in top[ORDER[0]]})
    ds = draws(courses)
    rows = []
    for rule in exp.RULES:
        pcs = {s: exp.counts(top, lab, s, rater, rule) for s in top}
        missing = [s for s, pc in pcs.items() if pc is None]
        if missing:
            raise SystemExit(f"unlabelled rows for {missing}")
        for m in ("P@1", "P@3"):
            for s in ORDER:
                ci = np.percentile([exp.value(pcs[s], d, m) for d in ds], [2.5, 97.5])
                rows.append({"rule": rule, "metric": m, "what": s, "value": exp.value(pcs[s], courses, m),
                             "ci_low": ci[0], "ci_high": ci[1],
                             "per_course": json.dumps({c: round(exp.value(pcs[s], [c], m), 3) for c in courses})})
            for x, y in DIFFS:
                diff = [exp.value(pcs[x], d, m) - exp.value(pcs[y], d, m) for d in ds]
                ci = np.percentile(diff, [2.5, 97.5])
                won = sum(exp.value(pcs[x], [c], m) > exp.value(pcs[y], [c], m) + 1e-12 for c in courses)
                rows.append({"rule": rule, "metric": m, "what": f"{x} - {y}",
                             "value": exp.value(pcs[x], courses, m) - exp.value(pcs[y], courses, m),
                             "ci_low": ci[0], "ci_high": ci[1],
                             "per_course": json.dumps({"courses where the first is higher": int(won),
                                                       "of": len(courses)})})
    return rows


def native(which: str, lab: dict) -> dict:
    """ESCOX's own output at each threshold: lines with no skill, skills per line, and P@1 of its
    highest-scoring returned skill (the ranked top 1 when its score is above the threshold)."""
    raw = json.loads((OUT / f"{which}_escox.json").read_text(encoding="utf-8"))
    out = {"meta": raw["meta"], "lines": len(raw["lines"])}
    for t in raw["meta"]["thresholds_run"]:
        got = {k: v[f"native_{t}"] for k, v in raw["lines"].items()}
        n = np.array([len(v) for v in got.values()])
        firsts = []
        for k, v in raw["lines"].items():
            if got[k]:
                u, s = v["top3"][0]
                assert s > t and u in got[k], f"{k}: the top 1 is not ESCOX's best returned skill"
                c, i = k.split("|")
                firsts.append(lab[(c, int(i), u)][RATER])
        out[f"threshold {t}"] = {
            "lines with no skill": int((n == 0).sum()), "share with no skill": float((n == 0).mean()),
            "skills per line, mean": float(n.mean()), "skills per line, median": float(np.median(n)),
            "skills per line, max": int(n.max()), "lines with a skill": len(firsts),
            "P@1 lenient where it returns one": (float(np.mean([f in exp.RULES["lenient"] for f in firsts]))
                                                 if firsts else None),
            "P@1 strict where it returns one": (float(np.mean([f in exp.RULES["strict"] for f in firsts]))
                                                if firsts else None)}
    frag = [len(v["fragments"]) for v in raw["lines"].values()]
    out["fragments per line"] = {"mean": float(np.mean(frag)), "max": int(max(frag)),
                                 "lines with no fragment": int(sum(f == 0 for f in frag))}
    out["unmatched URIs"] = sorted({u for v in raw["lines"].values() for u, _ in v["top3"]} - known_concepts())
    return out


def score(a) -> None:
    lab = round_labels(a.set)
    top = systems(a.set, known_concepts())
    path = exp.REPO_ROOT / "results" / f"escox_scores_{a.set}.csv"
    pd.DataFrame(table(top, lab, RATER)).to_csv(path, index=False)
    nat = native(a.set, lab)
    (exp.REPO_ROOT / "results" / f"escox_native_{a.set}.json").write_text(json.dumps(nat, indent=1),
                                                                         encoding="utf-8")
    print(f"score {a.set}: {path}; native at {[k for k in nat if k.startswith('threshold')]}")


def agree(a) -> None:
    """This round against the earlier round on the rows both labelled (reported, not merged), and the
    earlier round's rerank and EC numbers beside this round's."""
    new = round_labels(a.set)
    old = {(r["course"], int(r["line"]), r["skill_id"]): {"earlier": r["claude-uniform"]}
           for r in exp.read_sheet(EARLIER[a.set]) if r["claude-uniform"]}
    both = sorted(set(new) & set(old))
    x = [new[k][RATER] for k in both]
    y = [old[k]["earlier"] for k in both]
    len_ = lambda v: [s in exp.RULES["lenient"] for s in v]  # noqa: E731
    top = systems(a.set, known_concepts())
    two = {s: top[s] for s in SYSTEMS}
    courses = sorted({k.split("|")[0] for k in top["rerank"]})
    side = {}
    for rule in exp.RULES:
        for s in SYSTEMS:
            pn, po = exp.counts(two, new, s, RATER, rule), exp.counts(two, old, s, "earlier", rule)
            side[f"{s} P@3 {rule}"] = {"this round": exp.value(pn, courses, "P@3"),
                                       "earlier round": exp.value(po, courses, "P@3") if po else None}
    res = {"rows labelled in both rounds": len(both), "rows only in this round": len(set(new) - set(old)),
           "agreement, 3 verdicts": float(np.mean([p == q for p, q in zip(x, y)])),
           "kappa, 3 verdicts": exp.kappa(x, y),
           "agreement, lenient": float(np.mean([p == q for p, q in zip(len_(x), len_(y))])),
           "kappa, lenient": exp.kappa(len_(x), len_(y)),
           "this round's verdicts on those rows": dict(pd.Series(x).value_counts()),
           "earlier round's verdicts on those rows": dict(pd.Series(y).value_counts()),
           "P@3 side by side": side}
    res = json.loads(json.dumps(res, default=int))
    path = exp.REPO_ROOT / "results" / f"escox_agreement_{a.set}.json"
    path.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"agree {a.set}: {len(both)} shared rows -> {path}")


def returned(raw: dict, t: float) -> list[str]:
    """The lines ("course|line") where ESCOX's own output at threshold t holds a skill: a subset ESCOX selects."""
    return [k for k, v in raw.items() if v[f"native_{t}"]]


def subset(a) -> None:
    """Each system's top 1 on the lines where ESCOX at 0.6 returns a skill, with experiment 18's paired
    course bootstrap; at 0.8 only counts. Existing labels only: a missing one is reported, never labelled."""
    lab = round_labels(a.set)
    top = systems(a.set, known_concepts())
    raw = json.loads((OUT / f"{a.set}_escox.json").read_text(encoding="utf-8"))["lines"]
    out = {}
    for t in (0.6, 0.8):
        keys = returned(raw, t)
        one = {s: {k: top[s][k][:1] for k in keys} for s in ORDER}
        missing = [(s, k, u) for s in ORDER for k, us in one[s].items() for u in us
                   if (k.split("|")[0], int(k.split("|")[1]), u) not in lab]
        verdicts = {s: dict(pd.Series([lab[(k.split("|")[0], int(k.split("|")[1]), us[0])][RATER]
                                       for k, us in one[s].items()]).value_counts()) for s in ORDER}
        out[f"threshold {t}"] = {"lines": len(keys), "courses": sorted({k.split("|")[0] for k in keys}),
                                 "lines per course": dict(pd.Series([k.split("|")[0] for k in keys]).value_counts()),
                                 "top-1 labels missing": missing, "top-1 verdicts": verdicts}
        if t == 0.6 and not missing:
            rows = [r for r in table(one, lab, RATER) if r["metric"] == "P@1"]
            pd.DataFrame(rows).to_csv(exp.REPO_ROOT / "results" / f"escox_subset_{a.set}.csv", index=False)
    path = exp.REPO_ROOT / "results" / f"escox_subset_{a.set}.json"
    path.write_text(json.dumps(json.loads(json.dumps(out, default=int)), indent=1), encoding="utf-8")
    print(f"subset {a.set}: " + "; ".join(f"{k}: {v['lines']} lines, missing {len(v['top-1 labels missing'])}"
                                         for k, v in out.items()))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("lines", "prep", "check", "merge", "score", "agree", "subset"):
        p = sub.add_parser(name)
        p.add_argument("set", choices=("test", "dev"))
        if name == "prep":
            p.add_argument("--escox-skills", default="", help="ESCOX's skills.csv, for unmatched URIs' text")
    a = ap.parse_args()
    {"lines": lines, "prep": prep, "check": check, "merge": merge, "score": score, "agree": agree,
     "subset": subset}[a.cmd](a)


if __name__ == "__main__":
    main()
