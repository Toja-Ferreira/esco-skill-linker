"""Experiment 18, final test: docs/experiments/18_final_test_plan.md.

The frozen systems (commit 35512d0) on the test set's non-noise lines, the
blind pool and its labelling, and the human-check draw. Experiment 18's own
code is reused unchanged: the tool's top 3 (`tool_top`, `Resolver`), concept
names and definitions, the answer checks, the human-check draw and the
labelling loop. Where a dev function has its paths built in, it is called with
those paths pointed at the test files (`_test_paths`).

    python -m experiments.18_final_test run           # the 4 systems' top 3 -> test/eval/top3.json
    python -m experiments.18_final_test prep          # blind pool -> Claude batches, Gemini chunks, key
    python -m experiments.18_final_test check         # check saved Claude / Gemini answers
    python -m experiments.18_final_test check-gemini FILE
    python -m experiments.18_final_test merge         # labels -> test/eval/test_eval.csv
    python -m experiments.18_final_test human-check   # 60 rows (30/10/10/10), as on dev
    python -m experiments.18_final_test score         # dev's score on the test labels -> results/course_lines_test_scores.csv
    python -m experiments.18_final_test human-agree   # dev's human-agree on the test human check
"""

from __future__ import annotations

import argparse
import csv
import importlib
import json
import random
import time
from contextlib import contextmanager
from unittest import mock

import pandas as pd

exp = importlib.import_module("experiments.18_course_lines")

T = exp.D / "test"
E = T / "eval"
TOP3 = E / "top3.json"              # which system ranked what (the key); never shown to a labeller
POOL_KEY = E / "pool.key.json"      # opaque id -> (course, line, concept)
CLAUDE = E / "claude"
GEMINI = E / "gemini_web"
CLAUDE_PROMPT = E / "PROMPT_claude.md"
EVAL = E / "test_eval.csv"
HUMAN = E / "human_check.csv"
HUMAN_KEY = E / "human_check.answers.json"
LOG = E / "run.log"
SCORES = exp.REPO_ROOT / "results" / "course_lines_test_scores.csv"
# dev's score also runs its selection rule; on test it decides nothing (the systems are frozen)
SELECTION = E / "test_selection.json"
FROZEN = "35512d061d2e748450c2a0f3475ea258d82bfaa4"
DECISION = "\nCourse decision: None of these courses trains teachers.\n"

# Variant names as on dev, so experiment 18's scoring and human-check code apply unchanged.
SYSTEMS = {
    "bm25 0.4": {},                                            # current default
    "bm25 0.2, names 0.4": {"profile": "course_lines"},
    "bm25 0.1, qwen3-4b": {"profile": "course_lines_rerank"},
    # the same three with the skill-groups flag on (reported, not primary)
    "bm25 0.4, groups": {"skill_groups": True},
    "bm25 0.2, names 0.4, groups": {"bm25_weight": 0.2, "name_weight": 0.4, "skill_groups": True},
    "bm25 0.1, groups, qwen3-4b": {"bm25_weight": 0.1, "cross_rerank": "qwen3-4b", "cross_depth": 50,
                                   "skill_groups": True},
}


def log(msg: str) -> None:
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}"
    print(line, flush=True)
    E.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def tool_lines() -> list[dict]:
    """The test set's non-noise lines, as experiment 18's tool_lines reads dev."""
    out = []
    for p in sorted((T / "esco-tool").glob("*.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        for i, l in enumerate(x for x in c["lines"] if not x["noise"]):
            out.append({"course": c["course"], "line": i, "text": l["line"],
                        "cands": [x["label"] for x in l["candidates"]]})
    return out


def run(args) -> None:
    """Each system's top 3 on every non-noise line, one linker at a time."""
    import gc

    import torch

    from src.linker import SkillLinker
    lines = tool_lines()
    res = exp.Resolver()
    top: dict[str, dict[str, list[str]]] = {"tool": {}, "tool, groups": {}}
    for ln in lines:
        k = f"{ln['course']}|{ln['line']}"
        top["tool"][k] = exp.tool_top(ln["cands"], res, False)
        top["tool, groups"][k] = exp.tool_top(ln["cands"], res, True)
    timing = {}
    for v, kw in SYSTEMS.items():
        gc.collect()
        torch.cuda.empty_cache()
        L = SkillLinker("en", **kw)
        t0 = time.perf_counter()
        top[v] = {f"{ln['course']}|{ln['line']}": L.link(ln["text"], k=exp.TOP)[0] for ln in lines}
        timing[v] = (time.perf_counter() - t0) / len(lines)
        log(f"run {v}: {len(lines)} lines, {timing[v] * 1000:.0f} ms per line, "
            f"GPU {torch.cuda.memory_allocated() / 2**30:.2f} GiB")
        del L
    gc.collect()
    torch.cuda.empty_cache()
    E.mkdir(parents=True, exist_ok=True)
    TOP3.write_text(json.dumps(top, indent=1), encoding="utf-8")
    (E / "run_meta.json").write_text(json.dumps({"frozen_commit": FROZEN, "lines": len(lines),
                                                 "s_per_line": timing}, indent=1), encoding="utf-8")
    log(f"run done: {len(top)} variants x {len(lines)} lines -> {TOP3.name}")


def outputs(rater: str):
    if rater == "claude":
        return [(f, f.with_name(f.stem + ".labels.csv")) for f in sorted(CLAUDE.glob("batch_[0-9][0-9].csv"))]
    return [(f, GEMINI / "out" / f.name) for f in sorted(GEMINI.glob("chunk_[0-9][0-9].csv"))]


def prep(args) -> None:
    """The blind pool, as the dev uniform relabel: every (line, concept) in any
    system's top 3 (with and without groups) once, opaque ids, columns id,
    course, line, skill, definition (NO_DESC when ESCO has none), shuffled.
    Claude batches of 100, Gemini chunks of 200, the key outside both."""
    if [a for r in ("claude", "gemini") for _, a in outputs(r) if a.exists()]:
        raise SystemExit("answers are already saved; move them away first")
    top = json.loads(TOP3.read_text(encoding="utf-8"))
    text = {f"{ln['course']}|{ln['line']}": ln["text"] for ln in tool_lines()}
    info = exp.concept_info()
    pooled = sorted({(k, u) for v in top.values() for k, us in v.items() for u in us})
    rows = []
    for k, u in pooled:
        c, i = k.split("|")
        name, desc, _ = info.get(u, (u.removeprefix("unknown:"), "", ""))
        rows.append({"course": c, "line": text[k], "skill": name,
                     "definition": (desc or "").strip() or exp.NO_DESC, "_key": [c, int(i), u]})
    random.Random(108).shuffle(rows)
    key = {}
    for n, r in enumerate(rows, 1):
        r["id"] = f"t{n:04d}"
        key[r["id"]] = dict(zip(("course", "line", "skill_id"), r.pop("_key")))
    cols = ["id", "course", "line", "skill", "definition"]
    for folder, pat, size in ((CLAUDE, "batch_{:02d}.csv", exp.UNIFORM_BATCH), (GEMINI, "chunk_{:02d}.csv", exp.CHUNK)):
        folder.mkdir(parents=True, exist_ok=True)
        for f in folder.glob(pat.replace("{:02d}", "[0-9][0-9]")):
            f.unlink()
        for b in range(0, len(rows), size):
            pd.DataFrame(rows[b:b + size], columns=cols).to_csv(folder / pat.format(b // size + 1), index=False)
    (GEMINI / "out").mkdir(exist_ok=True)
    POOL_KEY.write_text(json.dumps(key, indent=1), encoding="utf-8")
    # Dev's prompts, with the test set's course decision in place of dev's.
    gem = exp.GEMINI_PROMPT.replace(exp.TEACHERS, DECISION)
    assert gem != exp.GEMINI_PROMPT and DECISION in gem
    (GEMINI / "GEMINI_PROMPT.md").write_text(gem, encoding="utf-8")
    task = exp.CLAUDE_TASK.replace(exp.RULE_TEXT, exp.RULE_TEXT + DECISION)
    assert task != exp.CLAUDE_TASK
    batches = sorted(CLAUDE.glob("batch_[0-9][0-9].csv"))
    per = 3                                   # batches per subagent, as on dev
    groups = [batches[a:a + per] for a in range(0, len(batches), per)]
    files = lambda g: ", ".join(str(f) for f in g)
    CLAUDE_PROMPT.write_text(
        "# Prompt given to each Claude subagent (final test)\n\n"
        "Verbatim. The dev prompt (`data/courses/eval/PROMPT_claude.md`) with the test set's course\n"
        "decision after the rule; each subagent got it with `{files}` replaced by its own batch files.\n\n"
        "---\n" + task + "---\n\n| Subagent | `{files}` |\n|---|---|\n"
        + "".join(f"| {n} | {files(g)} |\n" for n, g in enumerate(groups, 1)), encoding="utf-8")
    log(f"prep: {len(rows)} pooled rows -> {len(batches)} Claude batches ({len(groups)} subagents), "
        f"{-(-len(rows) // exp.CHUNK)} Gemini chunks; key {POOL_KEY.name}")


def check(args) -> None:
    for rater in ("claude", "gemini"):
        done = [(s, a) for s, a in outputs(rater) if a.exists()]
        errors = [e for s, a in done for e in exp.check_answer(s, a)]
        print(f"{rater}: {len(done)} of {len(outputs(rater))} answers saved; "
              + ("; ".join(errors) if errors else "all saved answers OK"))


def check_gemini(args) -> None:
    from pathlib import Path
    out = Path(args.file)
    chunk = GEMINI / out.name
    errors = exp.check_answer(chunk, out)
    n = len(exp.read_sheet(chunk))
    print("\n".join(errors) if errors else f"{out.name}: OK, {n} of {n} rows, all ids, valid verdicts")
    if errors:
        raise SystemExit(1)


def labels(rater: str) -> dict[tuple, str]:
    key = json.loads(POOL_KEY.read_text(encoding="utf-8"))
    out, errors = {}, []
    for sheet, ans in outputs(rater):
        if not ans.exists():
            continue
        bad = exp.check_answer(sheet, ans)
        if bad:
            errors += bad
            continue
        for r in exp.gemini_answer(ans):
            k = key[r["id"].strip()]
            out[(k["course"], k["line"], k["skill_id"])] = r["verdict"].strip().lower()
    if errors:
        raise SystemExit(f"{rater} labels refused:\n  " + "\n  ".join(errors))
    return out


def merge(args) -> None:
    """Every pooled row once with its Claude and Gemini labels, in the dev
    evaluation set's format (label columns claude-uniform, gemini-uniform)."""
    key = json.loads(POOL_KEY.read_text(encoding="utf-8"))
    text = {(ln["course"], ln["line"]): ln["text"] for ln in tool_lines()}
    info = exp.concept_info()
    got = {r: labels(r) for r in ("claude", "gemini")}
    with open(EVAL, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["course", "line", "evidence", "skill", "skill_id", "esco_definition",
                               "reuse_level", "set", *exp.LABELS], restval="")
        w.writeheader()
        for k in sorted({(v["course"], v["line"], v["skill_id"]) for v in key.values()}):
            c, i, u = k
            name, desc, reuse = info.get(u, (u.removeprefix("unknown:"), "", ""))
            w.writerow({"course": c, "line": i, "evidence": text[(c, i)], "skill": name, "skill_id": u,
                        "esco_definition": desc, "reuse_level": reuse, "set": "test",
                        "claude-uniform": got["claude"].get(k, ""), "gemini-uniform": got["gemini"].get(k, "")})
    log(f"merge: {len(key)} rows; claude {len(got['claude'])}, gemini {len(got['gemini'])} labels")


def eval_labels() -> dict[tuple, dict]:
    """The test evaluation set as experiment 18's eval_labels returns dev's.
    "claude-mixed", the column the dev human-check draw reads, is the test
    Claude label: the plan draws the test rows from the Claude labels."""
    out = {}
    for r in exp.read_sheet(EVAL):
        r["claude-mixed"] = r["claude-uniform"]
        out[(r["course"], int(r["line"]), r["skill_id"])] = r
    return out


@contextmanager
def _test_paths():
    """Experiment 18's functions, reading and writing the test files."""
    with mock.patch.multiple(exp, EVAL=EVAL, EVAL_KEY=TOP3, HUMAN=HUMAN, HUMAN_KEY=HUMAN_KEY, LOG=LOG,
                             SCORES=SCORES, SELECTION=SELECTION,
                             eval_labels=eval_labels, tool_lines=tool_lines):
        yield


def human_check(args) -> None:
    """60 rows exactly as on dev (30 disagreement, 10 4B rank 1, 10
    claude-wrong, 10 random), drawn with the test Claude labels."""
    if HUMAN.exists():
        raise SystemExit(f"{HUMAN} exists; it is not redrawn")
    if not all(r["claude-uniform"] for r in eval_labels().values()):
        raise SystemExit("every row needs its Claude label first (merge)")
    with _test_paths():
        exp.human_check(args)


def score(args) -> None:
    """Dev's score (2,000 course draws, seed 42, paired), on the test labels:
    Claude primary, Gemini alongside."""
    if not all(r["claude-uniform"] and r["gemini-uniform"] for r in eval_labels().values()):
        raise SystemExit("every row needs its Claude and Gemini labels first (merge)")
    with _test_paths():
        exp.score(argparse.Namespace(rater=None))


def human_agree(args) -> None:
    """Dev's human-agree on the test human check ("claude-mixed" is the test Claude label)."""
    with _test_paths():
        exp.human_agree(args)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "prep", "check", "merge", "human-check", "score", "human-agree"):
        sub.add_parser(name)
    cg = sub.add_parser("check-gemini")
    cg.add_argument("file")
    a = ap.parse_args()
    {"run": run, "prep": prep, "check": check, "check-gemini": check_gemini, "merge": merge,
     "human-check": human_check, "score": score, "human-agree": human_agree}[a.cmd](a)


if __name__ == "__main__":
    main()
