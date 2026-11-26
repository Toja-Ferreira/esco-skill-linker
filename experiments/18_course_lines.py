"""Course lines: the linker against the EC's ESCO Open Access Mapping tool.

Development set: 6 course pages (data/courses/text), split into lines by the
tool itself; its top 5 per line are in data/courses/esco-tool. The 123 lines
the tool kept (not noise) are scored. Labels: two LLM raters (Gemini, Claude)
for the 608 rows of the first comparison; rows any later variant adds are
labelled by Gemini only.

One fixed evaluation set. `pool` runs every variant this experiment compares
on every line, keeps each one's top 3, and writes a blind sheet (shuffled
within course, no source) of the (course, line, concept) rows that have no
label yet. `merge` folds the filled sheet in, giving the labelled set and the
key of which variant ranked what. `score` reports P@1 and P@3, strict and
lenient, per rater, with and without ESCO skill groups, with 95% intervals from
resampling the 6 courses, paired against the current linker and the tool.

Skill groups are not skills. "Without groups": our variants run with the
groups flag off; the tool's top 3 is its first 3 distinct concepts that are
not groups, from its top 5. "With groups": groups flag on; the tool as shown.

    python -m experiments.18_course_lines pool
    python -m experiments.18_course_lines merge data/courses/labels/2026-11-26_course_lines_new.csv
    python -m experiments.18_course_lines score
    python -m experiments.18_course_lines label     # your verdicts in data/courses/eval/human_check.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from src.linker import PROFILES, REPO_ROOT, SkillLinker, clean, clean_line
from src.retrieval.bm25 import build_documents
from src.retrieval.dense import MODELS, DenseIndex
from src.retrieval.rerank import rerank_at_depth

D = REPO_ROOT / "data" / "courses"
OLD_SHEETS = {"gemini": D / "labels" / "2026-11-26_tool_vs_linker.csv",
              "claude": D / "labels" / "2026-11-26_tool_vs_linker_claude.csv"}
OLD_KEY = D / "labels" / "2026-11-26_tool_vs_linker.top3.key.json"
NEW_SHEET = D / "labels" / "2026-11-26_course_lines_new.csv"
TOP3 = D / "eval" / "variants_top3.json"
EVAL = D / "2026-11-26_course_lines_eval.csv"
EVAL_KEY = D / "2026-11-26_course_lines_eval.key.json"
FIELDS = ["course", "row", "skill", "esco_definition", "evidence", "verdict",
          "note", "skill_id", "reuse_level"]
BATCHES = D / "eval" / "claude_batches"
GEMINI = D / "eval" / "gemini_web"
UNIFORM = D / "eval" / "claude_uniform"          # the uniform relabelling: blind batches + labels
UNIFORM_KEY = D / "eval" / "uniform.key.json"    # opaque id -> (course, line, concept); never in a batch folder
CLAUDE_PROMPT = D / "eval" / "PROMPT_claude.md"
RATER = "claude-uniform"                         # the primary label
LABELS = ["claude-uniform", "gemini-uniform", "claude-orig", "gemini-orig", "claude-new-overnight"]
NO_DESC = "(no ESCO description)"
TOP, DEPTH = 3, 50
WEIGHTS = (0.0, 0.1, 0.2, 0.3, 0.4)
NAME_WEIGHTS = (0.2, 0.4, 0.6, 0.8, 1.0)
CROSS = ("qwen3-0.6b", "qwen3-4b")


def tool_lines() -> list[dict]:
    out = []
    for p in sorted((D / "esco-tool").glob("*.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        for i, l in enumerate(x for x in c["lines"] if not x["noise"]):
            out.append({"course": c["course"], "line": i, "text": l["line"],
                        "cands": [x["label"] for x in l["candidates"]]})
    return out


class Resolver:
    """A label the tool shows -> one concept: skills' preferred labels, then
    their alternative and hidden ones, then the same for skill groups;
    ambiguous -> the first URI in sorted order (esco-course-agent's
    compare_tool rule, which knew skills only)."""

    def __init__(self, lang: str = "en"):
        lab = pd.read_parquet(REPO_ROOT / "data" / "processed" / "labels.parquet")
        skills = set(pd.read_parquet(REPO_ROOT / "data" / "processed" / "skills.parquet")["conceptUri"])
        lab = lab[(lab.language == lang) & lab.conceptUri.isin(skills)]
        rows = list(zip(lab.conceptUri, lab.labelType, lab.label))
        g = pd.read_csv(REPO_ROOT / "data" / "raw" / lang / f"skillGroups_{lang}.csv")
        self.groups = set(g.conceptUri)
        for u, p, a, h in zip(g.conceptUri, g.preferredLabel, g.altLabels, g.hiddenLabels):
            rows.append((u, "group preferred", p))
            for s in (a, h):
                if isinstance(s, str):
                    rows += [(u, "group other", x) for x in s.split("\n") if x.strip()]
        self.by: dict[str, dict[str, set]] = {}
        for u, kind, s in rows:
            kind = kind if kind.startswith("group") else ("preferred" if kind == "preferred" else "other")
            self.by.setdefault(s.strip().lower(), {}).setdefault(kind, set()).add(u)

    def __call__(self, label: str) -> str:
        """Skills first (preferred, then other labels), then skill groups: a
        label such as "mathematics" names both a skill and an ISCED-F field."""
        hit = self.by.get(label.strip().lower(), {})
        for kind in ("preferred", "other", "group preferred", "group other"):
            if hit.get(kind):
                return sorted(hit[kind])[0]
        return f"unknown:{label}"


def tool_top(cands: list[str], res: Resolver, groups: bool) -> list[str]:
    """With groups: the distinct concepts among the first 3 shown. Without:
    the first 3 distinct concepts that are not groups, from the top 5."""
    out = []
    for lab in (cands[:TOP] if groups else cands):
        u = res(lab)
        if not groups and (u in res.groups or u.startswith("unknown:")):
            continue
        if u not in out:
            out.append(u)
    return out[:TOP]


def prompt_index(L: SkillLinker, kind: str) -> DenseIndex:
    """EmbeddingGemma document index, with its query prompt, under another
    prompt format, for the prompt check. Cached like the deployed index."""
    texts = pd.read_parquet(REPO_ROOT / "data" / "processed" / "texts.parquet")
    labels = pd.read_parquet(REPO_ROOT / "data" / "processed" / "labels.parquet")
    uris = [u for u in L.uris if not L.skill_type.get(u) == "skill group"]
    t = texts[(texts.language == "en") & (texts.conceptKind == "skill")]
    pref, desc = dict(zip(t.conceptUri, t.preferredLabel)), dict(zip(t.conceptUri, t.description))
    a = labels[(labels.language == "en") & (labels.labelType == "alt")]
    alt: dict[str, list[str]] = {}
    for u, s in zip(a.conceptUri, a.label):
        alt.setdefault(u, []).append(s)
    docs = build_documents(uris, pref, alt, desc, "labels_desc")
    spec = MODELS["embeddinggemma"]
    if kind == "title":    # the model card's "title: {title} | text: {text}"
        docs = [f"title: {pref[u]} | text: {d}" for u, d in zip(uris, docs)]
        spec, q = replace(spec, doc_prefix=""), spec.query_prefix
    else:                  # symmetric: sentence similarity on both sides
        q = "task: sentence similarity | query: "
        spec = replace(spec, doc_prefix=q)
    idx = DenseIndex(spec, model=L.dense.model).build(uris, docs, "en", f"labels_desc_prompt_{kind}")
    idx.spec = replace(idx.spec, query_prefix=q)
    return idx


PARTS = D / "eval" / "parts"
LOG = D / "eval" / "pool.log"
GPU_LIMIT_GB = 11.0


def log(msg: str) -> None:
    line = f"{time.strftime('%H:%M:%S')}  {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def free_gpu() -> None:
    import gc

    import torch
    gc.collect()
    torch.cuda.empty_cache()
    log(f"GPU: {torch.cuda.memory_allocated() / 2**30:.2f} GiB allocated by this process")


def rerank_input(v: str) -> bool:
    """The first stages a reranker reorders: the BM25 weight sweep, without names."""
    return "names" not in v and not v.startswith("prompt")


def first_stages(groups: bool, lines: list[dict]) -> dict:
    """Every first-stage variant of one pass (skill groups off or on): top 50
    for the reranker inputs, top 3 for the rest. Runs in its own scope so every
    model it loads is freed when it returns."""
    g = ", groups" if groups else ""
    L = SkillLinker("en", name_weight=0.2, skill_groups=groups)
    grid = [(c, w, n) for c in (False, True) for w in WEIGHTS
            for n in (0.0,) + NAME_WEIGHTS if w + n <= 1.0 + 1e-9]
    out, timing, t_pass = {}, {}, time.perf_counter()
    step = max(1, len(grid) // 10)
    log(f"pass groups={groups}: {len(grid)} first-stage variants x {len(lines)} lines")
    for j, (c, w, n) in enumerate(grid, 1):
        L.lines, L.weight, L.name_weight = c, w, n
        v = f"bm25 {w:.1f}" + (f", names {n:.1f}" if n else "") + (", clean" if c else "") + g
        k = DEPTH if rerank_input(v) else TOP
        t0 = time.perf_counter()
        out[v] = {f"{ln['course']}|{ln['line']}": L.link(ln["text"], k=k)[0] for ln in lines}
        timing[v] = (time.perf_counter() - t0) / len(lines)
        if j % step == 0 or j == len(grid):
            log(f"  {j}/{len(grid)} variants, {time.perf_counter() - t_pass:.0f} s")
    if not groups:
        L.name_weight, L.weight, L.lines = 0.0, 0.4, False
        deployed = L.dense
        for kind in ("title", "sts"):        # the prompt check, at the deployed setting
            idx = prompt_index(L, kind)
            L.dense = idx
            out[f"prompt {kind}"] = {f"{ln['course']}|{ln['line']}": L.link(ln["text"], k=TOP)[0]
                                     for ln in lines}
            L.dense = deployed
            del idx
        log("  prompt check done")
    return {"top": out, "first_stage_s_per_line": timing}


def cross_scores(key: str, firsts: dict[str, dict], lines: list[dict], info: dict) -> dict:
    """Reranker scores for every (line text, candidate) a reranker input ranks
    in its top 50; the raw and the cleaned line are scored separately."""
    import torch

    from src.retrieval.rerank import RERANKERS, build_reranker
    pairs: set[tuple[str, str]] = set()
    for v, f in firsts.items():
        for ln in lines:
            text = clean(ln["text"])
            q = clean_line(text) if ", clean" in v else text
            pairs.update((q, u) for u in f[f"{ln['course']}|{ln['line']}"][:DEPTH])
    pairs = sorted(pairs)
    spec = RERANKERS[key]
    snap = next((Path.home() / ".cache" / "huggingface" / "hub"
                 / f"models--{spec.hf_name.replace('/', '--')}" / "snapshots").iterdir())
    need = sum(p.stat().st_size for p in snap.glob("*.safetensors")) / 2**30  # bf16 = fp16 size
    have = torch.cuda.memory_allocated() / 2**30
    log(f"{key}: {len(pairs)} pairs; GPU {have:.2f} GiB allocated + weights {need:.2f} GiB")
    if have + need > GPU_LIMIT_GB:
        raise SystemExit(f"{key} would need {have + need:.1f} GiB, over {GPU_LIMIT_GB} GiB; not loading")
    model = build_reranker(spec, device="cuda", progress=False)
    model.sanity_check()
    log(f"  loaded: {torch.cuda.memory_allocated() / 2**30:.2f} GiB allocated")
    text = {u: info[u][0] + (f". {info[u][1]}" if info[u][1] else "") for _, u in pairs}
    scores: dict[str, dict[str, float]] = {}
    chunk, t0 = max(1, len(pairs) // 10), time.perf_counter()
    for i in range(0, len(pairs), chunk):
        part = pairs[i:i + chunk]
        for (q, u), s in zip(part, model.score_pairs([(q, text[u]) for q, u in part])):
            scores.setdefault(q, {})[u] = s
        done = min(i + chunk, len(pairs))
        log(f"  {done}/{len(pairs)} pairs ({100 * done / len(pairs):.0f}%), {time.perf_counter() - t0:.0f} s")
    model.unload()
    del model
    return {"scores": scores, "pairs": len(pairs), "s_per_pair": (time.perf_counter() - t0) / len(pairs)}


def cached(path: Path, make):
    if path.exists():
        log(f"skip {path.name}: exists")
        return json.loads(path.read_text(encoding="utf-8"))
    out = make()
    path.write_text(json.dumps(out), encoding="utf-8")
    log(f"saved {path.name}")
    return out


def pool(args) -> None:
    PARTS.mkdir(parents=True, exist_ok=True)
    log("pool start")
    lines = tool_lines()
    passes = {}
    for groups in (False, True):
        passes[groups] = cached(PARTS / f"first_groups{int(groups)}.json",
                                lambda: first_stages(groups, lines))
        free_gpu()
    info = concept_info()
    firsts = {v: f for p in passes.values() for v, f in p["top"].items() if rerank_input(v)}
    cross = {key: cached(PARTS / f"cross_{key}.json", lambda: cross_scores(key, firsts, lines, info))
             for key in CROSS}
    free_gpu()

    res = Resolver()
    top: dict[str, dict[str, list[str]]] = {}
    for ln in lines:
        k = f"{ln['course']}|{ln['line']}"
        top.setdefault("tool, groups", {})[k] = tool_top(ln["cands"], res, True)
        top.setdefault("tool", {})[k] = tool_top(ln["cands"], res, False)
    for p in passes.values():
        for v, f in p["top"].items():
            top[v] = {k: us[:TOP] for k, us in f.items()}
    for key, c in cross.items():
        for v, f in firsts.items():
            top[f"{v}, {key}"] = {}
            for ln in lines:
                k = f"{ln['course']}|{ln['line']}"
                text = clean(ln["text"])
                q = clean_line(text) if ", clean" in v else text
                top[f"{v}, {key}"][k] = rerank_at_depth(f[k], c["scores"][q], DEPTH)[:TOP]
    timing = {v: t for p in passes.values() for v, t in p["first_stage_s_per_line"].items()}
    TOP3.write_text(json.dumps({"variants": top, "first_stage_s_per_line": timing,
                                "cross_s_per_pair": {k: c["s_per_pair"] for k, c in cross.items()}},
                               indent=1), encoding="utf-8")

    known = set(old_labels())
    text = {f"{ln['course']}|{ln['line']}": ln["text"] for ln in lines}
    pooled = {(k, u) for v in top.values() for k, us in v.items() for u in us}
    new = sorted((k, u) for k, u in pooled
                 if (k.split("|")[0], int(k.split("|")[1]), u) not in known)
    rows, key = [], []
    rng = random.Random(18)
    by_course: dict[str, list] = {}
    for k, u in new:
        by_course.setdefault(k.split("|")[0], []).append((k, u))
    for course, items in sorted(by_course.items()):
        rng.shuffle(items)
        for n, (k, u) in enumerate(items, 1):
            name, desc, reuse = info.get(u, (u.removeprefix("unknown:"), "", ""))
            rows.append({"course": course, "row": n, "skill": name, "esco_definition": desc,
                         "evidence": text[k], "verdict": "", "note": "", "skill_id": u,
                         "reuse_level": reuse})
            key.append({"course": course, "row": n, "line": int(k.split("|")[1]), "skill_id": u})
    with open(NEW_SHEET, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    NEW_SHEET.with_suffix(".key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    log(f"pool done: {len(top)} variants, {len(pooled)} (line, concept) rows, "
        f"{len(pooled) - len(new)} already labelled, {len(rows)} new -> {NEW_SHEET}")


def concept_info() -> dict[str, tuple[str, str, str]]:
    """uri -> (English preferred label, description, reuse level), skills and groups."""
    t = pd.read_parquet(REPO_ROOT / "data" / "processed" / "texts.parquet")
    t = t[(t.language == "en") & (t.conceptKind == "skill")]
    s = pd.read_parquet(REPO_ROOT / "data" / "processed" / "skills.parquet")
    reuse = dict(zip(s.conceptUri, s.reuseLevel.fillna("")))
    out = {u: (p, d or "", reuse.get(u, "")) for u, p, d in zip(t.conceptUri, t.preferredLabel, t.description)}
    g = pd.read_csv(REPO_ROOT / "data" / "raw" / "en" / "skillGroups_en.csv")
    out.update({u: (p, d if isinstance(d, str) else "", "skill group")
                for u, p, d in zip(g.conceptUri, g.preferredLabel, g.description)})
    return out


def read_sheet(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def old_labels() -> dict[tuple, dict]:
    """(course, line, concept) -> {"gemini": v, "claude": v} for the first sheet.
    Its tool labels that resolved to no skill ("unknown:<label>") are mapped to
    the skill group they name, so the groups variants reuse them."""
    res = Resolver()
    key = json.loads(OLD_KEY.read_text(encoding="utf-8"))
    sheets = {r: {(x["course"], int(x["row"])): x["verdict"].strip().lower()
                  for x in read_sheet(p)} for r, p in OLD_SHEETS.items()}
    out = {}
    for k in key:
        u = k["skill_id"]
        if u.startswith("unknown:"):
            u = res(u.removeprefix("unknown:"))
        out[(k["course"], k["line"], u)] = {r: s[(k["course"], k["row"])] for r, s in sheets.items()}
    return out


def original_hash() -> str:
    """SHA-256 of the two original sheets' rows, as read: the 608 labels that
    must never change."""
    import hashlib
    h = hashlib.sha256()
    for r, p in sorted(OLD_SHEETS.items()):
        for x in read_sheet(p):
            h.update(json.dumps([r, x["course"], x["row"], x["skill_id"], x["verdict"]]).encode())
    return h.hexdigest()


def new_labels(rater: str = "claude") -> dict[tuple[str, int], str]:
    """(course, row of NEW_SHEET) -> verdict from the overnight Claude batches
    (claude_batches/batch_NN.labels.csv; batch_00, the drift check, left out)."""
    assert rater == "claude"
    out = {}
    for f in sorted(BATCHES.glob("batch_*.labels.csv")):
        for r in read_sheet(f):
            if r["id"].rsplit(":", 1)[1].startswith("d"):   # the drift check, not a new row
                continue
            v = r["verdict"].strip().lower()
            if v not in ("right", "borderline", "wrong"):
                raise ValueError(f"{f.name}: id {r['id']}: verdict '{r['verdict']}'")
            c, n = r["id"].rsplit(":", 1)
            out[(c, int(n))] = v
    return out


def uniform_outputs(rater: str) -> list[tuple[Path, Path]]:
    """(input sheet, saved answer) pairs of the uniform relabelling for
    'claude' (subagent batches) or 'gemini' (pasted chunks)."""
    if rater == "claude":
        return [(f, f.with_name(f.stem + ".labels.csv"))   # teach_NN (the teacher decision) overrides batch_NN
                for p in ("batch_[0-9][0-9].csv", "teach_[0-9][0-9].csv") for f in sorted(UNIFORM.glob(p))]
    return [(f, GEMINI / "out" / f.name) for f in sorted(GEMINI.glob("chunk_*.csv"))]


def uniform_labels(rater: str) -> dict[tuple, str]:
    """(course, line, concept) -> verdict from the saved answers of the uniform
    relabelling, through uniform.key.json. Answers not saved yet are skipped;
    a saved answer that fails check_answer stops everything."""
    if not UNIFORM_KEY.exists():
        return {}
    key = json.loads(UNIFORM_KEY.read_text(encoding="utf-8"))
    out, errors = {}, []
    for sheet, ans in uniform_outputs(rater):
        if not ans.exists():
            continue
        bad = check_answer(sheet, ans)
        if bad:
            errors += bad
            continue
        for r in gemini_answer(ans):
            k = key[r["id"].strip()]
            out[(k["course"], k["line"], k["skill_id"])] = r["verdict"].strip().lower()
    if errors:
        raise SystemExit(f"{rater} uniform labels refused:\n  " + "\n  ".join(errors))
    return out


def merge(args) -> None:
    """The evaluation set: every pooled (course, line, concept) once, with each
    label kept in its own column (LABELS). claude-uniform is primary; the
    others are kept for reference: the original 608 (claude-orig,
    gemini-orig) and the overnight Claude labels of the 1,105 new rows."""
    before = original_hash()
    lines = {(ln["course"], ln["line"]): ln["text"] for ln in tool_lines()}
    info = concept_info()
    rows = {k: {"set": "original 608", "claude-orig": v["claude"], "gemini-orig": v["gemini"]}
            for k, v in old_labels().items()}
    key = {(k["course"], k["row"]): k for k in
           json.loads(NEW_SHEET.with_suffix(".key.json").read_text(encoding="utf-8"))}
    for ck, v in new_labels("claude").items():
        k = key[ck]
        rows.setdefault((k["course"], k["line"], k["skill_id"]), {"set": "new 1105"})["claude-new-overnight"] = v
    got = {}
    for rater in ("claude", "gemini"):
        got[rater] = uniform_labels(rater)
        for k, v in got[rater].items():
            if k not in rows:
                raise SystemExit(f"a {rater} uniform label for a row outside the pool: {k}")
            rows[k][f"{rater}-uniform"] = v
    with open(EVAL, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["course", "line", "evidence", "skill", "skill_id", "esco_definition",
                               "reuse_level", "set", *LABELS], restval="")
        w.writeheader()
        for (c, i, u), v in sorted(rows.items()):
            name, desc, reuse = info.get(u, (u.removeprefix("unknown:"), "", ""))
            w.writerow({"course": c, "line": i, "evidence": lines[(c, i)], "skill": name, "skill_id": u,
                        "esco_definition": desc, "reuse_level": reuse, **v})
    top = json.loads(TOP3.read_text(encoding="utf-8"))["variants"]
    EVAL_KEY.write_text(json.dumps(top, indent=1), encoding="utf-8")
    after = original_hash()
    if after != before:
        raise SystemExit("the original 608 labelled rows changed during merge")
    log(f"merge: {EVAL.name}: {len(rows)} rows; uniform labels claude {len(got['claude'])}, "
        f"gemini {len(got['gemini'])}; original 608 rows unchanged (sha256 {after[:12]})")


RULES = {"strict": {"right"}, "lenient": {"right", "borderline"}}
PRIMARY = (RATER, "lenient", "P@3")
SCORES = REPO_ROOT / "results" / "course_lines_scores.csv"
SELECTION = REPO_ROOT / "results" / "course_lines_selection.json"


def counts(top: dict, lab: dict, v: str, rater: str, rule: str) -> dict[str, np.ndarray] | None:
    """course -> [hits@1, n@1, hits@3, n@3] for one variant; None when any of
    its top-3 rows lacks a label from this rater."""
    out: dict[str, np.ndarray] = {}
    for k, us in top[v].items():
        c, i = k.split("|")
        acc = out.setdefault(c, np.zeros(4))
        for r, u in enumerate(us, 1):
            verdict = lab.get((c, int(i), u), {}).get(rater, "")
            if verdict == "":
                return None
            hit = verdict in RULES[rule]
            acc += [hit * (r == 1), r == 1, hit, 1]
    return out


def value(pc: dict, cs, metric: str) -> float:
    s = sum(pc[c] for c in cs)
    return s[0] / s[1] if metric == "P@1" else s[2] / s[3]


def cost(v: str) -> tuple:
    """Simpler or cheaper first: no reranker < qwen3-0.6b < qwen3-4b, then no
    name index, then fewer options."""
    return ("qwen3-4b" in v, "qwen3-0.6b" in v, "names" in v, v.count(","))


def grid_point(v: str) -> tuple | None:
    """(family, fixed settings, coordinates) for the neighbour rule; None for
    variants without a grid (the prompt check, current, the tool)."""
    if v.startswith(("prompt", "tool")):
        return None
    cfg = parse_variant(v)
    fam = family(v)[1]
    fixed = (fam, cfg["lines"], cfg["cross_rerank"], cfg["skill_groups"], bool(cfg["name_weight"]))
    return fixed, (round(cfg["bm25_weight"] * 10), round(cfg["name_weight"] * 5))


def neighbours(v: str, pool: list[str]) -> list[str]:
    g = grid_point(v)
    if g is None:
        return []
    out = []
    for w in pool:
        h = grid_point(w)
        if h and h[0] == g[0] and sum(abs(x - y) for x, y in zip(h[1], g[1])) == 1:
            out.append(w)
    return out


def select(pcs: dict[str, dict], courses: list[str], candidates: list[str]) -> str:
    """The fixed selection rule (step D), on the given courses:
    1. a variant must beat the current linker on the primary metric over these
       courses, and so must at least one grid neighbour (variants with no grid,
       the prompt check, are exempt);
    2. it must beat the current linker on at least 2/3 of these courses
       (4 of 6, 4 of 5);
    3. the best primary score wins; among those within 0.01 of it, the
       simplest or cheapest (`cost`). Nothing qualifies -> "bm25 0.4"."""
    cur = pcs["bm25 0.4"]
    base = value(cur, courses, "P@3")
    beats = {v for v in candidates if value(pcs[v], courses, "P@3") > base + 1e-12}
    need = -(-2 * len(courses) // 3)
    ok = []
    for v in beats:
        nb = neighbours(v, candidates)
        if grid_point(v) is not None and nb and not any(n in beats for n in nb):
            continue
        won = sum(value(pcs[v], [c], "P@3") > value(cur, [c], "P@3") + 1e-12 for c in courses)
        if won >= need:
            ok.append(v)
    if not ok:
        return "bm25 0.4"
    best = max(value(pcs[v], courses, "P@3") for v in ok)
    near = [v for v in ok if value(pcs[v], courses, "P@3") >= best - 0.01]
    return min(near, key=lambda v: (cost(v), -value(pcs[v], courses, "P@3"), v))


def selection_path(rater: str) -> Path:
    return SELECTION if rater == RATER else SELECTION.with_name(f"course_lines_selection_{rater}.json")


def score(args) -> None:
    """Every fully labelled variant on the same 123 lines; intervals from
    resampling the 6 courses (2,000 draws, seed 42), paired."""
    rater_main = getattr(args, "rater", None) or RATER
    lab = eval_labels()
    top = json.loads(EVAL_KEY.read_text(encoding="utf-8"))
    courses = sorted({k.split("|")[0] for k in top["tool"]})
    rng = np.random.default_rng(42)
    draws = [list(rng.choice(courses, len(courses))) for _ in range(2000)]
    rows, unlabelled = [], []
    for v in top:
        for rater in dict.fromkeys((rater_main, RATER, "gemini-uniform")):
            for rule in RULES:
                pc = counts(top, lab, v, rater, rule)
                if pc is None:
                    if rater == rater_main and rule == "lenient":
                        unlabelled.append(v)
                    continue
                groups = "groups" in v
                row = {"variant": v, "groups": groups, "family": family(v)[1], "rater": rater, "rule": rule}
                for m in ("P@1", "P@3"):
                    row[m] = value(pc, courses, m)
                    row[f"{m} ci"] = np.percentile([value(pc, d, m) for d in draws], [2.5, 97.5]).round(3).tolist()
                    for name, ref in (("current", "bm25 0.4"), ("tool", "tool, groups" if groups else "tool")):
                        pr = counts(top, lab, ref, rater, rule)
                        if pr is None or ref == v:
                            continue
                        row[f"{m} - {name}"] = value(pc, courses, m) - value(pr, courses, m)
                        row[f"{m} - {name} ci"] = np.percentile(
                            [value(pc, d, m) - value(pr, d, m) for d in draws], [2.5, 97.5]).round(3).tolist()
                        row[f"{m} courses beating {name}"] = sum(
                            value(pc, [c], m) > value(pr, [c], m) + 1e-12 for c in courses)
                    row[f"{m} per course"] = {c: round(value(pc, [c], m), 3) for c in courses}
                rows.append(row)
    df = pd.DataFrame(rows)
    out = SCORES if rater_main == RATER else SCORES.with_name(f"course_lines_scores_{rater_main}.csv")
    df.to_csv(out, index=False)

    # Step D: the selection rule, on the primary metric.
    rater, rule, _ = PRIMARY
    rater = rater_main
    pcs = {v: counts(top, lab, v, rater, rule) for v in top}
    pcs = {v: pc for v, pc in pcs.items() if pc is not None}
    ours = [v for v in pcs if not v.startswith("tool") and "groups" not in v]
    cpu = [v for v in ours if not any(k in v for k in CROSS)]
    sel = {"rater": rater, "unlabelled_variants": sorted(set(unlabelled)), "variants_scored": len(pcs)}
    for name, cands in (("cpu", cpu), ("overall", ours)):
        win = select(pcs, courses, cands)
        loco = []
        for c in courses:
            rest = [x for x in courses if x != c]
            pick = select(pcs, rest, cands)
            loco.append({"held_out": c, "picked": pick,
                         "gain_vs_current": value(pcs[pick], [c], "P@3") - value(pcs["bm25 0.4"], [c], "P@3"),
                         "vs_tool": value(pcs[pick], [c], "P@3") - value(pcs["tool"], [c], "P@3")})
        sel[name] = {"winner": win, "P@3": value(pcs[win], courses, "P@3"),
                     "gain_vs_current": value(pcs[win], courses, "P@3") - value(pcs["bm25 0.4"], courses, "P@3"),
                     "vs_tool": value(pcs[win], courses, "P@3") - value(pcs["tool"], courses, "P@3"),
                     "courses_won": int(sum(value(pcs[win], [c], "P@3") > value(pcs["bm25 0.4"], [c], "P@3") + 1e-12
                                        for c in courses)),
                     "loco": loco,
                     "loco_mean_gain_vs_current": float(np.mean([x["gain_vs_current"] for x in loco])),
                     "loco_mean_vs_tool": float(np.mean([x["vs_tool"] for x in loco]))}
    # Best single change per family (for the regression check).
    best = {}
    for v in ours:
        f = family(v)[1]
        if v != "bm25 0.4" and (f not in best or value(pcs[v], courses, "P@3") > value(pcs[best[f]], courses, "P@3")):
            best[f] = v
    sel["best_per_family"] = best
    out = selection_path(rater_main)
    out.write_text(json.dumps(sel, indent=1), encoding="utf-8")
    if not pcs:
        raise SystemExit(f"score ({rater}): no variant is fully labelled yet")
    log(f"score ({rater}): {len(pcs)} variants fully labelled, {len(set(unlabelled))} not; "
        f"cpu winner {sel['cpu']['winner']}, overall {sel['overall']['winner']}")


def parse_variant(v: str) -> dict:
    """A variant name -> SkillLinker settings. "bm25 0.2, names 0.4, clean,
    groups, qwen3-0.6b"; "current" is the deployed configuration; "prompt
    title" and "prompt sts" are the deployed configuration with another
    EmbeddingGemma prompt format (the prompt check)."""
    out = {"bm25_weight": 0.4, "name_weight": 0.0, "lines": False,
           "skill_groups": False, "cross_rerank": None, "prompt": None}
    if v == "current":
        return out
    if v in ("prompt title", "prompt sts"):
        return {**out, "prompt": v.split()[1]}
    for part in (p.strip() for p in v.split(",")):
        if part.startswith("bm25 "):
            out["bm25_weight"] = float(part.split()[1])
        elif part.startswith("names "):
            out["name_weight"] = float(part.split()[1])
        elif part == "clean":
            out["lines"] = True
        elif part == "groups":
            out["skill_groups"] = True
        elif part in CROSS:
            out["cross_rerank"] = part
        else:
            raise ValueError(f"unknown variant part '{part}' in '{v}'")
    return out


def bench(args) -> None:
    """Occupation-description benchmark (the repo's main benchmark): each
    variant ranks the skills for every description of a split; nDCG@10 etc.
    against essential and optional gold, and the paired difference from the
    deployed configuration (2,000 resamples over occupations, seed 42)."""
    import importlib

    from src.eval.metrics import aggregate, evaluate_query
    exp13 = importlib.import_module("experiments.13_fusion")
    splits, texts, labels, skills, gold = exp13.load()
    occ = texts[(texts.language == "en") & (texts.conceptKind == "occupation")]
    desc = dict(zip(occ.conceptUri, occ.description))
    queries = splits.loc[splits.split == args.split, "conceptUri"].tolist()
    if args.limit:
        queries = queries[:args.limit]
    out_dir = REPO_ROOT / "results" / "course_lines_bench"
    out_dir.mkdir(parents=True, exist_ok=True)
    variants = ["current"] + [v for v in args.variant if v != "current"]
    per: dict[str, dict] = {}
    L, built = None, None
    for v in variants:
        cfg = parse_variant(v)
        path = out_dir / f"{args.split}_{'_'.join(v.replace(',', '').split())}.csv"
        if path.exists() and not args.limit:
            per[v] = pd.read_csv(path).set_index("query").to_dict("index")
            log(f"bench {v}: cached")
            continue
        need = (cfg["skill_groups"], cfg["cross_rerank"], bool(cfg["name_weight"]), cfg["prompt"])
        if built != need:
            L = None
            free_gpu()
            L = SkillLinker("en", skill_groups=cfg["skill_groups"],
                            cross_rerank=cfg["cross_rerank"],
                            name_weight=0.2 if cfg["name_weight"] else 0.0)
            if cfg["prompt"]:
                L.dense = prompt_index(L, cfg["prompt"])
            built = need
        L.weight, L.name_weight, L.lines = cfg["bm25_weight"], cfg["name_weight"], cfg["lines"]
        t0 = time.perf_counter()
        per[v] = {q: evaluate_query(L.link(desc[q], k=10)[0], gold[q]) for q in queries}
        secs = (time.perf_counter() - t0) / len(queries)
        if not args.limit:
            pd.DataFrame.from_dict(per[v], orient="index").rename_axis("query").to_csv(path)
        log(f"bench {v}: {secs * 1000:.0f} ms per description")
    rows = []
    rng = np.random.default_rng(42)
    idx = rng.integers(0, len(queries), size=(2000, len(queries)))
    for v in variants:
        agg = aggregate(list(per[v].values()))
        row = {"variant": v, "split": args.split, "queries": len(queries),
               **{m: agg[m] for m in ("ndcg@10", "precision@10", "recall@10", "mrr")}}
        for m in ("ndcg@10", "precision@10"):
            d = np.array([per[v][q][m] - per["current"][q][m] for q in queries])
            row[f"{m} - current"] = d.mean()
            row[f"{m} - current ci"] = np.percentile(d[idx].mean(axis=1), [2.5, 97.5]).round(4).tolist()
        rows.append(row)
    df = pd.DataFrame(rows)
    if not args.limit:
        df.to_csv(REPO_ROOT / "results" / f"course_lines_bench_{args.split}.csv", index=False)
    print(df.to_string(index=False))


CAP, BATCH = 2500, 100


def family(v: str) -> tuple[int, str]:
    """Labelling priority of a variant (lower first) and its family."""
    if v.startswith("tool") and "groups" not in v:
        return 0, "a: current and tool"
    if "groups" in v:
        return 6, "g: skill groups on"
    if v.startswith("prompt"):
        return 3, "d: query prompt"
    if any(k in v for k in CROSS):
        return 5, "f: reranker"
    if "names" in v:
        return 4, "e: name-level fusion"
    if v == "bm25 0.4":
        return 0, "a: current and tool"
    if "clean" in v:
        return 2, "c: line cleaning"
    return 1, "b: BM25 weight"


def label_prep(args) -> None:
    """Blind batches for the labelling subagents: id, line, skill, definition.
    batch_00 is the drift check (50 random rows of the original Claude sheet,
    answers kept in claude_batches_answers/); then the new rows in the
    priority order of `family`, at most CAP. The key stays out of the batch
    folder; the subagents read only that folder."""
    top = json.loads(TOP3.read_text(encoding="utf-8"))["variants"]
    new = read_sheet(NEW_SHEET)
    key = {(k["course"], k["line"], k["skill_id"]): k for k in
           json.loads(NEW_SHEET.with_suffix(".key.json").read_text(encoding="utf-8"))}
    sheet = {(r["course"], int(r["row"])): r for r in new}
    order: list = []
    seen: set = set()
    for v in sorted(top, key=lambda v: (family(v)[0], v)):
        for k, us in top[v].items():
            c, i = k.split("|")
            for u in us:
                kk = key.get((c, int(i), u))
                if kk and (c, kk["row"]) not in seen:
                    seen.add((c, kk["row"]))
                    order.append((c, kk["row"]))
    take = order[:CAP]
    BATCHES.mkdir(parents=True, exist_ok=True)
    ans = D / "eval" / "claude_batches_answers"
    ans.mkdir(parents=True, exist_ok=True)
    old = read_sheet(OLD_SHEETS["claude"])
    drift = random.Random(50).sample(old, 50)
    rows = [{"id": f"{r['course']}:d{n:02d}", "line": r["evidence"], "skill": r["skill"],
             "definition": r["esco_definition"]} for n, r in enumerate(drift)]
    pd.DataFrame(rows).to_csv(BATCHES / "batch_00.csv", index=False)
    pd.DataFrame([{"id": f"{r['course']}:d{n:02d}", "course": r["course"], "row": r["row"], "verdict": r["verdict"]}
                  for n, r in enumerate(drift)]).to_csv(ans / "drift_answers.csv", index=False)
    for b in range(0, len(take), BATCH):
        part = take[b:b + BATCH]
        pd.DataFrame([{"id": f"{c}:{n}", "line": sheet[(c, n)]["evidence"], "skill": sheet[(c, n)]["skill"],
                       "definition": sheet[(c, n)]["esco_definition"]} for c, n in part]
                     ).to_csv(BATCHES / f"batch_{b // BATCH + 1:02d}.csv", index=False)
    covered = {}
    took = set(take)
    for v in top:
        need = {(c, key[(c, int(i), u)]["row"]) for k, us in top[v].items()
                for c, i in [k.split("|")] for u in us if (c, int(i), u) in key}
        covered[v] = not (need - took)
    (D / "eval" / "label_coverage.json").write_text(json.dumps(covered, indent=1), encoding="utf-8")
    log(f"label-prep: {len(order)} new rows needed, {len(take)} in {-(-len(take) // BATCH)} batches; "
        f"{sum(covered.values())}/{len(covered)} variants fully covered")


CHUNK = 200
TEACHERS = """
Course decision: the course plurilingual-intercultural-education trains
teachers; no other course here does.
"""
TEACH_COURSE = "plurilingual-intercultural-education"
TEACH_SKILL = r"^(teach|educate|instruct|provide training|train)\b"

RULE_TEXT = """You are labelling candidate ESCO skills for single lines of university course
pages. Each CSV row has an `id`, the `course` the line comes from, a `line`
from that course page, a candidate ESCO `skill` and its ESCO `definition`. Use
the definition to understand what the skill means; then judge only whether the
line supports it. Judge each row on its own, using only the line shown (not the
rest of the course, not other rows).

Verdicts:
- right: the line names or covers the topic (for knowledge items; a line that
  only names the topic counts), or shows students doing the activity (for
  skills and competences).
- borderline: the topic is named but the activity is not shown, or it is only
  partly covered, or the skill is too generic to be sure.
- wrong: the words match in another sense (e.g. "Ohm's Law" -> canon law), or
  the line does not support the skill. Skills of the form "teach X",
  "educate on X" or "provide training in X" are wrong unless the course trains
  teachers.
"""

GEMINI_PROMPT = """# Labelling instructions for Gemini (paste with each chunk)

Paste everything between the two lines below, then the whole contents of one
chunk file (`chunk_NN.csv`) underneath it. Save Gemini's answer as
`out/chunk_NN.csv` (same number) in this folder.

---
""" + RULE_TEXT + TEACHERS + """
Answer with CSV only, no commentary, no code fences, exactly one line per input
row, in the input order, with this header:

id,verdict

where id is copied exactly and verdict is one of right, borderline, wrong.
---
"""

CLAUDE_TASK = RULE_TEXT + """
Files: {files} (in that order). Read ONLY these files. Do not open, list or
search any other file or folder (no key files, no other CSV, JSON or Markdown,
no code, no git). Do not run any program except to read these files and write
your output files.

Output: for each batch_NN.csv, write batch_NN.labels.csv in the same folder with
header `id,verdict` and one line per input row (every id exactly once, copied
exactly), verdict one of right, borderline, wrong. Write each batch's output as
soon as you finish it, before starting the next. Pair each verdict with its id
explicitly; don't rely on position in a bare list. Work through every row
carefully; don't guess in bulk. Read files in chunks if they are long.

When done, reply with just: the files written and the count of
right/borderline/wrong per file.
"""
UNIFORM_BATCH, UNIFORM_AGENTS = 100, 6


def uniform_prep(args) -> None:
    """One labelling condition for every pooled row (the original 608 and the
    1,105 new): opaque ids (u0001...), columns id, course, line, skill,
    definition (full; NO_DESC when ESCO has none), shuffled together. Claude
    subagent batches of UNIFORM_BATCH in claude_uniform/, Gemini chunks of
    CHUNK in gemini_web/, the same ids and order; the key outside both.
    Refuses to overwrite saved answers."""
    if [a for r in ("claude", "gemini") for _, a in uniform_outputs(r) if a.exists()]:
        raise SystemExit("answers are already saved; move them away first")
    lab = eval_labels()
    rows = [{"course": c, "line": r["evidence"], "skill": r["skill"],
             "definition": r["esco_definition"].strip() or NO_DESC, "_key": [c, i, u]}
            for (c, i, u), r in sorted(lab.items())]
    random.Random(1713).shuffle(rows)
    key = {}
    for n, r in enumerate(rows, 1):
        r["id"] = f"u{n:04d}"
        key[r["id"]] = dict(zip(("course", "line", "skill_id"), r.pop("_key")))
    cols = ["id", "course", "line", "skill", "definition"]
    for folder, pat, size in ((UNIFORM, "batch_{:02d}.csv", UNIFORM_BATCH), (GEMINI, "chunk_{:02d}.csv", CHUNK)):
        folder.mkdir(parents=True, exist_ok=True)
        for f in folder.glob(pat.replace("{:02d}", "*")):
            f.unlink()
        for b in range(0, len(rows), size):
            pd.DataFrame(rows[b:b + size], columns=cols).to_csv(folder / pat.format(b // size + 1), index=False)
    (GEMINI / "out").mkdir(exist_ok=True)
    UNIFORM_KEY.write_text(json.dumps(key, indent=1), encoding="utf-8")
    (GEMINI / "GEMINI_PROMPT.md").write_text(GEMINI_PROMPT, encoding="utf-8")
    batches = sorted(UNIFORM.glob("batch_[0-9][0-9].csv"))
    per = -(-len(batches) // UNIFORM_AGENTS)
    groups = [batches[a:a + per] for a in range(0, len(batches), per)]
    files = lambda g: ", ".join(str(f) for f in g)
    CLAUDE_PROMPT.write_text(
        "# Prompt given to each Claude subagent (uniform relabelling)\n\n"
        "Verbatim. Each subagent got this text with `{files}` replaced by its own batch files\n"
        "(table below); it wrote `batch_NN.labels.csv` beside each batch. The rule (from \"You are\n"
        "labelling\" to the end of the verdicts) is word for word the rule in\n"
        "`gemini_web/GEMINI_PROMPT.md`.\n\n---\n" + CLAUDE_TASK + "---\n\n"
        "| Subagent | `{files}` |\n|---|---|\n"
        + "".join(f"| {n} | {files(g)} |\n" for n, g in enumerate(groups, 1)), encoding="utf-8")
    assert len(key) == len(lab) and len(set(key)) == len(rows)
    old = GEMINI / ".." / "gemini_web.key.json"
    if old.exists():
        old.unlink()                     # the earlier chunks' key; in git history
    log(f"uniform-prep: {len(rows)} rows -> {len(batches)} Claude batches in {UNIFORM.name}/ "
        f"({len(groups)} subagents), {-(-len(rows) // CHUNK)} Gemini chunks in {GEMINI.name}/")



def agreement(a_col: str, b_col: str) -> dict:
    """Two label columns of the evaluation set on the rows both have: agreement
    and Cohen's kappa, three verdicts, lenient (wrong vs not) and strict (right
    vs not), and the confusion table."""
    pairs = [(r[a_col], r[b_col]) for r in eval_labels().values() if r[a_col] and r[b_col]]
    if not pairs:
        return {"rows": 0}
    a, b = map(list, zip(*pairs))
    out = {"rows": len(pairs), "columns": [a_col, b_col]}
    for name, f in (("three verdicts", lambda x: x), ("lenient", lambda x: x != "wrong"),
                    ("strict", lambda x: x == "right")):
        fa, fb = [f(x) for x in a], [f(x) for x in b]
        out[name] = {"agreement": float(np.mean([x == y for x, y in zip(fa, fb)])), "kappa": kappa(fa, fb)}
    out["confusion"] = pd.crosstab(pd.Series(a, name=a_col), pd.Series(b, name=b_col)).to_dict()
    out["lenient share"] = {a_col: float(np.mean([x != "wrong" for x in a])),
                            b_col: float(np.mean([x != "wrong" for x in b]))}
    return out


def gemini_answer(out: Path) -> list[dict]:
    """A saved Gemini answer as rows, without code fences around it."""
    import io
    text = out.read_text(encoding="utf-8-sig").strip().strip("`").removeprefix("csv").strip()
    return list(csv.DictReader(io.StringIO(text + "\n")))


def check_answer(chunk: Path, out: Path) -> list[str]:
    """What is wrong with a saved answer to one chunk; [] if nothing."""
    if not out.exists():
        return [f"{chunk.name}: no output saved as {out}"]
    want = [r["id"] for r in read_sheet(chunk)]
    got = gemini_answer(out)
    ids = [(r.get("id") or "").strip() for r in got]
    errors = []
    if len(ids) != len(want):
        errors.append(f"{out.name}: {len(ids)} rows, expected {len(want)}")
    missing = [i for i in want if i not in set(ids)]
    extra = [i for i in ids if i not in set(want)]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    for name, x in (("missing ids", missing), ("extra ids or lines", extra), ("duplicated ids", dup)):
        if x:
            errors.append(f"{out.name}: {len(x)} {name}, e.g. {x[:5]}")
    bad = [r.get("id") for r in got if (r.get("verdict") or "").strip().lower() not in ("right", "borderline", "wrong")]
    if bad:
        errors.append(f"{out.name}: {len(bad)} rows with an invalid verdict, e.g. {bad[:5]}")
    return errors


def check_gemini(args) -> None:
    """Check one saved answer (gemini_web/out/chunk_NN.csv) against its chunk."""
    out = Path(args.file)
    chunk = GEMINI / out.name
    if not chunk.exists():
        raise SystemExit(f"no chunk named {out.name} in {GEMINI}; name the answer after its chunk")
    errors = check_answer(chunk, out)
    n = len(read_sheet(chunk))
    print("\n".join(errors) if errors else f"{out.name}: OK, {n} of {n} rows, all ids, valid verdicts")
    if errors:
        raise SystemExit(1)


def merge_gemini(args) -> None:
    """Validate every pasted Gemini answer against its chunk (same ids, in any
    order, each once; verdicts right/borderline/wrong), then merge."""
    errors = []
    for f, out in uniform_outputs("gemini"):
        errors += check_answer(f, out)
    if errors:
        raise SystemExit("merge-gemini refused:\n  " + "\n  ".join(errors))
    for _, f in uniform_outputs("gemini"):   # fences stripped, as read
        rows = gemini_answer(f)
        with open(f, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, ["id", "verdict"], extrasaction="ignore")
            w.writeheader()
            w.writerows({"id": r["id"].strip(), "verdict": r["verdict"].strip().lower()} for r in rows)
    merge(args)


def rescore(args) -> None:
    """Steps C to E with the uniform Gemini labels beside the uniform Claude
    labels; first, how well this Gemini run reproduces the original Gemini
    labels on the 608 rows (different prompt and fields, so a drift check of
    the conditions, not of the model alone)."""
    drift = agreement("gemini-orig", "gemini-uniform")
    (REPO_ROOT / "results" / "course_lines_gemini_drift.json").write_text(json.dumps(drift, indent=1),
                                                                         encoding="utf-8")
    print(f"Gemini drift check ({drift['rows']} original rows, relabelled with GEMINI_PROMPT.md):")
    for name in ("three verdicts", "lenient", "strict"):
        if name in drift:
            print(f"  {name:15} agreement {drift[name]['agreement']:.2f}  kappa {drift[name]['kappa']:.2f}")
    if drift["rows"]:
        print(f"  lenient share: original {drift['lenient share']['gemini-orig']:.2f}, "
              f"now {drift['lenient share']['gemini-uniform']:.2f}")
        if drift["three verdicts"]["agreement"] < 0.8:
            print("  ! below 0.8: this run does not reproduce the original Gemini labelling well")
    raters = (RATER, "gemini-uniform")
    for rater in raters:
        args.rater = rater
        score(args)
    sel = {r: json.loads(selection_path(r).read_text()) for r in raters}
    for name in ("cpu", "overall"):
        print(f"{name:8} " + "  ".join(f"{r}: {sel[r][name]['winner']:32}" for r in raters))
        print(f"{'':8} LOCO gain vs current: " + "  ".join(
            f"{r} {sel[r][name]['loco_mean_gain_vs_current']:+.3f}" for r in raters))
        print(f"{'':8} LOCO vs tool:         " + "  ".join(
            f"{r} {sel[r][name]['loco_mean_vs_tool']:+.3f}" for r in raters))
    print()
    print(headline(raters))
    args.variant = sorted({sel[r][n]["winner"] for r in sel for n in ("cpu", "overall")}
                          | set(sel["gemini-uniform"]["best_per_family"].values()))
    args.split, args.limit = "test", 0
    bench(args)


def profile_variant(name: str) -> str:
    """The experiment-18 variant a PROFILES entry is."""
    p = PROFILES[name]
    return (f"bm25 {p['bm25_weight']:.1f}" + (f", names {p['name_weight']:.1f}" if p.get("name_weight") else "")
            + (f", {p['cross_rerank']}" if p.get("cross_rerank") else ""))


def headline(raters: tuple[str, ...]) -> str:
    """The report's headline table (lenient P@3, groups excluded), one column
    per rater for each figure, as markdown."""
    rows = [("current (BM25 0.4)", "bm25 0.4", None), ("tool", "tool", None)]
    for name, sel_key in (("course_lines", "cpu"), ("course_lines_rerank", "overall")):
        v = profile_variant(name)
        rows.append((f"`{name}` ({v})", v, sel_key))
    if "bm25 0.2, names 0.2" not in [r[1] for r in rows]:
        rows.insert(3, ("previous `course_lines` (bm25 0.2, names 0.2)", "bm25 0.2, names 0.2", "cpu"))
    sc = {}
    for r in raters:
        df = pd.read_csv(SCORES if r == RATER else SCORES.with_name(f"course_lines_scores_{r}.csv"))
        sc[r] = df[(df.rater == r) & (df.rule == "lenient")].set_index("variant")
    sel = {r: json.loads(selection_path(r).read_text()) for r in raters}

    def diff(x, ci):
        if pd.isna(x):
            return ""
        lo, hi = json.loads(ci)
        return f"{x:+.3f} [{lo:+.3f}, {hi:+.3f}]"

    def loco(r, v, key):
        if key is None:
            return ""
        s = sel[r][key]
        if s["winner"] != v:
            return f"not picked ({s['winner']})"
        return f"{s['loco_mean_gain_vs_current']:+.3f} / {s['loco_mean_vs_tool']:+.3f}"

    cols = [("P@3", lambda r, v, k: f"{sc[r].at[v, 'P@3']:.3f}"),
            ("− current [95% CI]", lambda r, v, k: diff(sc[r].at[v, "P@3 - current"], sc[r].at[v, "P@3 - current ci"])),
            ("courses won (of 6)", lambda r, v, k: "" if pd.isna(sc[r].at[v, "P@3 courses beating current"])
             else f"{int(sc[r].at[v, 'P@3 courses beating current'])}"),
            ("− tool [95% CI]", lambda r, v, k: diff(sc[r].at[v, "P@3 - tool"], sc[r].at[v, "P@3 - tool ci"])),
            ("LOCO − current / − tool", loco)]
    out = ["| |" + "".join(f" {c}, {r.split('-')[0]} |" for c, _ in cols for r in raters),
           "|---|" + "---|" * (len(cols) * len(raters))]
    for label, v, key in rows:
        out.append(f"| {label} | " + " | ".join(f(r, v, key) for _, f in cols for r in raters) + " |")
    return "\n".join(out)


HUMAN = D / "eval" / "human_check.csv"
HUMAN_KEY = D / "eval" / "human_check.answers.json"
HEADLINE, TOOL, CURRENT = "bm25 0.1, qwen3-4b", "tool", "bm25 0.4"
CPU_PROFILE = "bm25 0.2, names 0.2"


def eval_labels() -> dict[tuple, dict]:
    """(course, line, concept) -> evaluation-set row, plus "claude-mixed": the
    provisional Claude label before the uniform relabelling (original for the
    608, overnight for the new rows), which chose the human-check rows."""
    out = {}
    for r in read_sheet(EVAL):
        r["claude-mixed"] = r["claude-orig"] or r["claude-new-overnight"]
        out[(r["course"], int(r["line"]), r["skill_id"])] = r
    return out


def human_check(args) -> None:
    """60 rows that test the headline, blind (course, line, skill; shuffled):
    - 30 "disagreement" rows, 5 per course: an item one of the 4B profile and
      the tool (groups excluded) has in its top 3 with a right/borderline
      Claude label, the other system lacks on that line; balanced between the
      two sides where a course allows;
    - 10 "4B rank 1" rows: the 4B profile's rank 1 where the current linker's
      top 3 doesn't have it;
    - 10 "claude-wrong" rows: one-sided items Claude labelled wrong, 5 from
      each system's top 3, round-robin over the courses;
    - 10 "random" rows from the whole labelled set.
    The key (category, side, concept; no verdicts) goes to a separate file."""
    lab = eval_labels()
    top = json.loads(EVAL_KEY.read_text(encoding="utf-8"))
    text = {(ln["course"], ln["line"]): ln["text"] for ln in tool_lines()}
    good = lambda c, i, u: lab[(c, i, u)]["claude-mixed"] in ("right", "borderline")
    rng = random.Random(50)
    side: dict[str, dict[str, list]] = {}
    for k in top[HEADLINE]:
        c, i = k.split("|")[0], int(k.split("|")[1])
        r, t = top[HEADLINE][k], top[TOOL][k]
        for name, mine, other in (("4B", r, t), ("tool", t, r)):
            side.setdefault(c, {"4B": [], "tool": []})[name] += [(c, i, u) for u in mine
                                                                  if u not in other and good(c, i, u)]
    chosen: dict[tuple, dict] = {}
    for c in sorted(side):
        pools = {n: rng.sample(v, len(v)) for n, v in side[c].items()}
        picked = []
        while len(picked) < 5 and any(pools.values()):
            for n in ("4B", "tool"):
                if pools[n] and len(picked) < 5:
                    picked.append((n, pools[n].pop()))
        for n, x in picked:
            chosen[x] = {"category": "disagreement", "side": n}
    short = 30 - len(chosen)
    if short:          # a course with fewer than 5: fill from the other courses
        rest = [(n, x) for c in side for n in ("4B", "tool") for x in side[c][n] if x not in chosen]
        for n, x in rng.sample(rest, short):
            chosen[x] = {"category": "disagreement", "side": n}
    rank1 = [(k.split("|")[0], int(k.split("|")[1]), top[HEADLINE][k][0]) for k in top[HEADLINE]
             if top[HEADLINE][k][0] not in top[CURRENT][k]]
    for x in rng.sample([x for x in rank1 if x not in chosen], 10):
        chosen[x] = {"category": "4B rank 1", "side": "4B"}
    wrong: dict[str, dict[str, list]] = {}
    for k in top[HEADLINE]:
        c, i = k.split("|")[0], int(k.split("|")[1])
        r, t = top[HEADLINE][k], top[TOOL][k]
        for name, mine, other in (("4B", r, t), ("tool", t, r)):
            wrong.setdefault(name, {}).setdefault(c, []).extend(
                (c, i, u) for u in mine if u not in other and lab[(c, i, u)]["claude-mixed"] == "wrong")
    for name in ("4B", "tool"):          # 5 per side, round-robin over the courses
        pools = {c: rng.sample(v, len(v)) for c, v in sorted(wrong[name].items())}
        order = rng.sample(sorted(pools), len(pools))
        n = 0
        while n < 5 and any(pools.values()):
            for c in order:
                if pools[c] and n < 5:
                    x = pools[c].pop()
                    if x not in chosen:
                        chosen[x] = {"category": "claude-wrong", "side": name}
                        n += 1
    for x in rng.sample(sorted(x for x in lab if x not in chosen), 10):
        chosen[x] = {"category": "random", "side": ""}
    items = list(chosen.items())
    rng.shuffle(items)
    rows, key = [], {}
    for n, ((c, i, u), meta) in enumerate(items):
        rows.append({"id": f"h{n:02d}", "course": c, "line": text[(c, i)], "skill": lab[(c, i, u)]["skill"],
                     "definition": lab[(c, i, u)]["esco_definition"].strip() or NO_DESC, "verdict": ""})
        key[f"h{n:02d}"] = {"course": c, "line": i, "skill_id": u, **meta}
    pd.DataFrame(rows).to_csv(HUMAN, index=False)
    HUMAN_KEY.write_text(json.dumps(key, indent=1), encoding="utf-8")
    log(f"human-check: {len(rows)} rows -> {HUMAN} "
        f"({pd.Series([k['category'] for k in key.values()]).value_counts().to_dict()}; "
        f"answers in {HUMAN_KEY.name}: don't open before labelling)")


def kappa(a: list, b: list) -> float:
    cats = sorted(set(a) | set(b), key=str)
    po = np.mean([x == y for x, y in zip(a, b)])
    pe = sum((a.count(c) / len(a)) * (b.count(c) / len(b)) for c in cats)
    return float((po - pe) / (1 - pe)) if pe < 1 else float("nan")


def human_agree(args) -> None:
    """Your verdicts in human_check.csv against the uniform Claude and Gemini
    labels and the provisional Claude labels that chose the rows, per category; then the 4B-vs-tool lenient P@3 gap recomputed on the
    disagreement rows with your labels."""
    key = json.loads(HUMAN_KEY.read_text(encoding="utf-8"))
    lab = eval_labels()
    mine = {r["id"]: r["verdict"].strip().lower() for r in read_sheet(HUMAN)}
    done = {i for i, v in mine.items() if v in ("right", "borderline", "wrong")}
    print(f"{len(done)} of {len(key)} rows labelled")
    ok = lambda v: v in ("right", "borderline")
    print("The 60 rows were sampled with the old labels (claude-mixed); categories keep that meaning.")
    for rater in (RATER, "gemini-uniform", "claude-mixed"):
        print(f"\nyou vs {rater}" + (" (primary)" if rater == RATER else " (secondary)"))
        for cat in ("disagreement", "4B rank 1", "claude-wrong", "random", "all"):
            pairs = [(mine[i], lab[(k["course"], k["line"], k["skill_id"])][rater]) for i, k in key.items()
                     if i in done and (cat == "all" or k["category"] == cat)]
            pairs = [(a, b) for a, b in pairs if b]
            if not pairs:
                print(f"  {cat:13} no rows with both labels")
                continue
            a, b = map(list, zip(*pairs))
            la, lb = [ok(x) for x in a], [ok(x) for x in b]
            print(f"  {cat:13} n={len(pairs):2}  three verdicts: agreement {np.mean([x == y for x, y in pairs]):.2f}, "
                  f"kappa {kappa(a, b):.2f}  |  lenient: agreement {np.mean([x == y for x, y in zip(la, lb)]):.2f}, "
                  f"kappa {kappa(la, lb):.2f}")

    # The gap: lenient P@3 differs only through items one system has and the
    # other lacks. The rater's count of good one-sided items, scaled by the share
    # you confirm on each side, plus its wrong ones scaled by the share you'd
    # call good. Your rates come from the sampled one-sided rows (categories
    # "disagreement" and "claude-wrong"), split by the given column's verdict.
    top = json.loads(EVAL_KEY.read_text(encoding="utf-8"))
    slots = {s: sum(len(v) for v in top[s].values()) for s in (HEADLINE, TOOL)}
    sides = (("4B", HEADLINE, TOOL), ("tool", TOOL, HEADLINE))
    sampled = [(i, k) for i, k in key.items() if i in done and k["category"] in ("disagreement", "claude-wrong")]

    def gaps(col: str) -> None:
        g = lambda c, i, u: ok(lab[(c, i, u)][col])
        one = {n: [0, 0] for n, _, _ in sides}           # [good, wrong] one-sided items
        shared = {n: 0 for n, _, _ in sides}
        for n, s, o in sides:
            for k in top[s]:
                c, i = k.split("|")[0], int(k.split("|")[1])
                for u in top[s][k]:
                    if u in top[o][k]:
                        shared[n] += g(c, i, u)
                    else:
                        one[n][0 if g(c, i, u) else 1] += 1

        def rate(n: str, good: bool) -> tuple[float, int]:
            xs = [ok(mine[i]) for i, k in sampled if k["side"] == n
                  and ok(lab[(k["course"], k["line"], k["skill_id"])][col]) == good]
            return (float(np.mean(xs)) if xs else float("nan"), len(xs))
        conf = {n: rate(n, True) for n, _, _ in sides}
        rescue = {n: rate(n, False) for n, _, _ in sides}

        def gap(gs: dict, ws: dict) -> float:
            p = {n: (shared[n] + one[n][0] * gs[n] + one[n][1] * ws[n]) / slots[s] for n, s, _ in sides}
            return p["4B"] - p["tool"]
        one_, zero = {"4B": 1.0, "tool": 1.0}, {"4B": 0.0, "tool": 0.0}
        print(f"  one-sided items {col} calls right/borderline: 4B {one['4B'][0]}, tool {one['tool'][0]}; "
              f"wrong: 4B {one['4B'][1]}, tool {one['tool'][1]}")
        print(f"  {col} right/borderline, you confirm: 4B {conf['4B'][0]:.2f} (n={conf['4B'][1]}), "
              f"tool {conf['tool'][0]:.2f} (n={conf['tool'][1]})")
        print(f"  {col} wrong, you call right/borderline: 4B {rescue['4B'][0]:.2f} (n={rescue['4B'][1]}), "
              f"tool {rescue['tool'][0]:.2f} (n={rescue['tool'][1]})")
        print(f"  {'gap with ' + col + ' labels':52}{gap(one_, zero):+.3f}")
        print(f"  {'its good one-sided items scaled by your rates':52}{gap({n: conf[n][0] for n in conf}, zero):+.3f}")
        print(f"  {'... plus its wrong ones you would call good':52}"
              f"{gap({n: conf[n][0] for n in conf}, {n: rescue[n][0] for n in rescue}):+.3f}")

    print("\n4B profile vs tool, lenient P@3 (groups excluded)")
    print("  Note: the 60 rows were sampled with the old labels (claude-mixed); the categories keep that")
    print("  meaning. Your rates use the sampled one-sided rows, split by each column's own verdict.")
    print(f"\n  primary: {RATER}")
    gaps(RATER)
    print("\n  secondary: claude-mixed (the old labels the sample was drawn with)")
    gaps("claude-mixed")
    print("  (items shared by both systems cancel out of the gap)")


def teach_prep(args) -> None:
    """The teacher-training decision: every row of TEACH_COURSE whose skill is
    a teach/educate/instruct/provide-training skill, as one blind batch
    (claude_uniform/teach_01.csv, same opaque ids) for one fresh subagent,
    whose labels override the batch labels in claude-uniform."""
    import re
    key = json.loads(UNIFORM_KEY.read_text(encoding="utf-8"))
    ids = {(k["course"], k["line"], k["skill_id"]): i for i, k in key.items()}
    lab = eval_labels()
    rows = sorted(({"id": ids[k], "course": k[0], "line": r["evidence"], "skill": r["skill"],
                    "definition": r["esco_definition"].strip() or NO_DESC}
                   for k, r in lab.items() if k[0] == TEACH_COURSE and re.search(TEACH_SKILL, r["skill"], re.I)),
                  key=lambda r: r["id"])
    out = UNIFORM / "teach_01.csv"
    if out.with_name("teach_01.labels.csv").exists():
        raise SystemExit("teach_01.labels.csv exists; move it away first")
    pd.DataFrame(rows, columns=["id", "course", "line", "skill", "definition"]).to_csv(out, index=False)
    log(f"teach-prep: {len(rows)} rows -> {out}")


def conditions(args) -> None:
    """How much the headline depends on the labelling conditions: the drift
    check of the overnight Claude subagents (50 original rows), the uniform
    relabelling against each earlier column, and the headline split by the
    half of the evaluation set (original 608 / new 1,105) each item is in."""
    old = {(r["course"], r["row"]): r["verdict"].strip().lower() for r in read_sheet(OLD_SHEETS["claude"])}
    ans = {r["id"]: (r["course"], r["row"]) for r in read_sheet(D / "eval" / "claude_batches_answers" /
                                                                "drift_answers.csv")}
    new = {r["id"]: r["verdict"].strip().lower() for r in read_sheet(BATCHES / "batch_00.labels.csv")}
    a, b = [old[ans[i]] for i in new], [new[i] for i in new]
    print(f"Claude drift check: {len(a)} original rows, original label (rows) x overnight subagent (columns)")
    print(pd.crosstab(pd.Series(a, name="original"), pd.Series(b, name="overnight"), margins=True).to_string())
    print(f"right/borderline: original {sum(x != 'wrong' for x in a)}, overnight {sum(x != 'wrong' for x in b)}; "
          f"moved up {sum(o < n for o, n in zip(map(ORDER.get, a), map(ORDER.get, b)))}, "
          f"down {sum(o > n for o, n in zip(map(ORDER.get, a), map(ORDER.get, b)))}")
    for x, y in (("claude-orig", RATER), ("claude-new-overnight", RATER), ("gemini-orig", "gemini-uniform"),
                 (RATER, "gemini-uniform")):
        ag = agreement(x, y)
        if ag["rows"]:
            print(f"\n{x} x {y}: {ag['rows']} rows, agreement {ag['three verdicts']['agreement']:.2f} "
                  f"(kappa {ag['three verdicts']['kappa']:.2f}), lenient share {ag['lenient share'][x]:.3f} -> "
                  f"{ag['lenient share'][y]:.3f}")
            print(pd.DataFrame(ag["confusion"]).fillna(0).astype(int).to_string())

    lab = eval_labels()
    top = json.loads(EVAL_KEY.read_text(encoding="utf-8"))
    systems = {"current": CURRENT, "tool": TOOL, "CPU profile": CPU_PROFILE, "4B profile": HEADLINE}
    for col in ("claude-mixed", RATER):
        if not all(r[col] for r in lab.values()):
            continue
        print(f"\nHeadline by half, lenient P@3, groups excluded, labels {col}")
        print(f"  {'':12} {'P@3':>6} {'items in 608':>12} {'hits':>5} {'items in new':>12} {'hits':>5}"
              f" {'prec 608':>8} {'prec new':>8}")
        stat = {}
        for name, v in systems.items():
            st = {"orig": [0, 0], "new": [0, 0]}
            for k, us in top[v].items():
                c, i = k.split("|")
                for u in us:
                    r = lab[(c, int(i), u)]
                    h = st["orig" if r["set"] == "original 608" else "new"]
                    h[0] += 1
                    h[1] += r[col] in RULES["lenient"]
            n = st["orig"][0] + st["new"][0]
            stat[name] = st
            print(f"  {name:12} {(st['orig'][1] + st['new'][1]) / n:6.3f} {st['orig'][0]:12} {st['orig'][1]:5} "
                  f"{st['new'][0]:12} {st['new'][1]:5} {st['orig'][1] / max(st['orig'][0], 1):8.3f} "
                  f"{st['new'][1] / max(st['new'][0], 1):8.3f}")
        n = sum(len(us) for us in top[TOOL].values())
        d = {h: (stat["4B profile"][h][1] - stat["tool"][h][1]) / n for h in ("orig", "new")}
        print(f"  4B - tool gap {d['orig'] + d['new']:+.3f} = {d['orig']:+.3f} from items in the original 608 "
              f"+ {d['new']:+.3f} from items in the new rows")
        for h, name in (("original 608", "only original rows"), ("new 1105", "only new rows")):
            ks = [k for k in top[TOOL] if all(lab[(k.split("|")[0], int(k.split("|")[1]), u)]["set"] == h
                                              for v in systems.values() for u in top[v][k])]
            if ks:
                p = {s: np.mean([lab[(k.split("|")[0], int(k.split("|")[1]), u)][col] in RULES["lenient"]
                                 for k in ks for u in top[v][k]]) for s, v in systems.items()}
                print(f"  lines whose 4 systems' items are {name}: {len(ks)}; P@3 " +
                      ", ".join(f"{s} {x:.3f}" for s, x in p.items()) +
                      f"; 4B - tool {p['4B profile'] - p['tool']:+.3f}")
            else:
                print(f"  lines whose 4 systems' items are {name}: 0")
            pair = {"4B profile": HEADLINE, "tool": TOOL}
            ks = [k for k in top[TOOL] if all(lab[(k.split("|")[0], int(k.split("|")[1]), u)]["set"] == h
                                              for v in pair.values() for u in top[v][k])]
            if ks:
                p = {s: np.mean([lab[(k.split("|")[0], int(k.split("|")[1]), u)][col] in RULES["lenient"]
                                 for k in ks for u in top[v][k]]) for s, v in pair.items()}
                print(f"  lines whose 4B and tool items are {name}: {len(ks)}; P@3 4B {p['4B profile']:.3f}, "
                      f"tool {p['tool']:.3f}; 4B - tool {p['4B profile'] - p['tool']:+.3f}")


ORDER = {"wrong": 0, "borderline": 1, "right": 2}


def getch() -> str:
    """One key press, without Enter (falls back to a line of input)."""
    import sys
    try:
        import termios
        import tty
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            return sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
    except Exception:
        return (input("> ").strip() or " ")[0]


def label(args, key=getch, out=print) -> tuple[int, int]:
    """Label the human-check sheet one row at a time. Shows only the sheet's own
    fields; never opens the answers file. Saves after every key."""
    import os
    import shutil
    import textwrap
    path = Path(args.sheet)
    width = min(100, shutil.get_terminal_size().columns - 2)
    rows = read_sheet(path)
    fields = list(rows[0].keys())
    keys = {"1": "right", "2": "borderline", "3": "wrong"}

    def save():
        tmp = path.with_name(path.name + ".tmp")
        with open(tmp, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fields)
            w.writeheader()
            w.writerows(rows)
        os.replace(tmp, path)  # never leaves a half-written sheet

    pos = next((i for i, r in enumerate(rows) if not r["verdict"].strip()), len(rows))
    skipped = set()
    while 0 <= pos < len(rows):
        r = rows[pos]
        out("\033[2J\033[H", end="")
        out("Rule: use the definition to understand the skill, then judge only the line. right = line covers "
            "the topic / shows the activity; borderline = topic only, partial or too generic; "
            "wrong = other sense or unsupported.\n")
        out(f"{pos + 1}/{len(rows)}   course: {r['course']}\n")
        out(f"LINE:  {r['line']}\n")
        out(f"SKILL: {r['skill']}")
        out("\n".join(textwrap.wrap((r.get("definition") or "").strip() or NO_DESC, width,
                                   initial_indent="  ", subsequent_indent="  ")) + "\n")
        out(f"current: {r['verdict'] or '(none)'}\n")
        out("1 right   2 borderline   3 wrong   b back   s skip   q quit")
        k = key().lower()
        if k in keys:
            r["verdict"] = keys[k]
            skipped.discard(pos)
            save()
            pos += 1
        elif k == "b":
            pos = max(0, pos - 1)
        elif k == "s":
            if not r["verdict"].strip():
                skipped.add(pos)
            pos += 1
        elif k in ("q", "\x03"):
            break
    done = sum(1 for r in rows if r["verdict"].strip())
    out(f"\n{done}/{len(rows)} labelled, {len(skipped)} skipped this session; saved to {path}")
    return done, len(skipped)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pool")
    sub.add_parser("merge")
    sc = sub.add_parser("score")
    sc.add_argument("--rater", default=None, help=f"label column (default {RATER}); claude-mixed = provisional")
    sub.add_parser("conditions")
    sub.add_parser("uniform-prep")
    sub.add_parser("teach-prep")
    sub.add_parser("label-prep")
    sub.add_parser("merge-gemini")
    cg = sub.add_parser("check-gemini", help="check one saved Gemini answer against its chunk")
    cg.add_argument("file")
    sub.add_parser("rescore")
    sub.add_parser("human-check")
    sub.add_parser("human-agree")
    lb = sub.add_parser("label", help="label human_check.csv in the terminal, one key per row")
    lb.add_argument("sheet", nargs="?", default=str(HUMAN))
    b = sub.add_parser("bench")
    b.add_argument("variant", nargs="*", default=[])
    b.add_argument("--split", default="test", choices=["dev", "test"])
    b.add_argument("--limit", type=int, default=0, help="first N queries only, not saved")
    a = ap.parse_args()
    {"pool": pool, "merge": merge, "score": score, "bench": bench,
     "label-prep": label_prep, "uniform-prep": uniform_prep, "teach-prep": teach_prep, "conditions": conditions, "merge-gemini": merge_gemini, "check-gemini": check_gemini,
     "rescore": rescore, "human-check": human_check, "human-agree": human_agree,
     "label": label}[a.cmd](a)


if __name__ == "__main__":
    main()
