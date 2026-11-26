"""Phase 0 diagnosis: where the linker loses to the EC tool on the 6 dev courses."""
import csv, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "/home/toja/esco-skill-linker")
from src.linker import SkillLinker, top_n, clean
from src.retrieval.bm25 import tokenize
from rank_bm25 import BM25Okapi

D = Path("/home/toja/esco-skill-linker/data/courses")
OUT = Path(sys.argv[1])

key = json.loads((D / "labels/2026-11-26_tool_vs_linker.top3.key.json").read_text())
rat = {}
for name, f in (("gem", "2026-11-26_tool_vs_linker.csv"), ("cla", "2026-11-26_tool_vs_linker_claude.csv")):
    rat[name] = {(r["course"], int(r["row"])): r["verdict"] for r in csv.DictReader(open(D / "labels" / f, encoding="utf-8-sig"))}

tool = {json.loads(p.read_text())["course"]: json.loads(p.read_text()) for p in sorted((D / "esco-tool").glob("*.json"))}
lines = {}
for c, d in tool.items():
    for i, l in enumerate(x for x in d["lines"] if not x["noise"]):
        lines[(c, i)] = {"text": l["line"], "cands": [x["label"] for x in l["candidates"]], "tool": {}, "ours": {}}
for k in key:
    ln = lines[(k["course"], k["line"])]
    v = {r: rat[r][(k["course"], k["row"])] for r in rat}
    e = {"uri": k["skill_id"], "v": v, "tool_label": k["tool_label"]}
    if k["tool_rank"]:
        ln["tool"].setdefault(k["tool_rank"], e)
    if k["linker_rank"]:
        ln["ours"].setdefault(k["linker_rank"], e)

L = SkillLinker("en")
labels = pd.read_parquet("/home/toja/esco-skill-linker/data/processed/labels.parquet")
labels = labels[(labels.language == "en") & labels.conceptUri.isin(set(L.uris))]
ltype = {}  # lowercase label -> set of (uri, type)
for u, t, s in zip(labels.conceptUri, labels.labelType, labels.label):
    ltype.setdefault(s.strip().lower(), set()).add((u, t))
skills = pd.read_parquet("/home/toja/esco-skill-linker/data/processed/skills.parquet")
reuse = dict(zip(skills.conceptUri, skills.reuseLevel.fillna("")))
tx = pd.read_parquet("/home/toja/esco-skill-linker/data/processed/texts.parquet")
tx = tx[(tx.language=="en")&(tx.conceptKind=="skill")]
desc = dict(zip(tx.conceptUri, tx.description.fillna("")))
nalt = labels[labels.labelType!="preferred"].groupby("conceptUri").size().to_dict()
stype = dict(zip(skills.conceptUri, skills.skillType.fillna("")))

# label-level BM25 (each label its own doc; skill score = max over labels)
lab_uris = labels.conceptUri.to_numpy()
lab_bm25 = BM25Okapi([tokenize(s, L.bm25.stemmer, L.bm25.stopwords) for s in labels.label])
uri_pos = {u: i for i, u in enumerate(L.uris)}
lab_idx = np.array([uri_pos[u] for u in lab_uris])


def max_by_skill(vals):
    out = np.full(len(L.uris), -np.inf)
    np.maximum.at(out, lab_idx, vals)
    return out


def rank_of(scores, uri):
    s = scores[uri_pos[uri]]
    return int((scores > s).sum()) + 1


def how(e):
    if e["uri"].startswith("unknown:"):
        return "unknown"
    lab = e["tool_label"].strip().lower()
    types = {t for u, t in ltype.get(lab, set()) if u == e["uri"]}
    for t in ("preferred", "alt", "hidden"):
        if t in types:
            return t
    return "other"


def shape(t):
    w = len(t.split())
    num = bool(re.match(r"^\s*(\d+[\.\)\-]|[•\-\*·]|[a-z]\))", t))
    return ("<=4w" if w <= 4 else "5-12w" if w <= 12 else ">12w"), num


rows = []
model = L.dense.model
for (c, i), ln in lines.items():
    if 1 not in ln["tool"] or 1 not in ln["ours"]:
        continue
    text = clean(ln["text"])
    tok = tokenize(text, L.bm25.stemmer, L.bm25.stopwords)
    bm = L.bm25.bm25.get_scores(tok) if tok else np.zeros(len(L.uris))
    qv = L.dense.encode_queries([text])[0]
    de = L.dense.scores_for(qv)
    fused = dict(L.first_stage(text))
    fs = np.array([fused.get(u, -1.0) for u in L.uris])
    lb = max_by_skill(lab_bm25.get_scores(tok)) if tok else np.zeros(len(L.uris))
    for sysname in ("tool", "ours"):
        for r, e in sorted(ln[sysname].items()):
            if r > 3:
                continue
            u = e["uri"]
            known = not u.startswith("unknown:")
            rows.append({
                "course": c, "line": i, "text": ln["text"], "words": len(text.split()),
                "shape": shape(text)[0], "numbered": shape(text)[1], "system": sysname, "rank": r,
                "uri": u, "label": L.label.get(u, e["tool_label"]), "tool_label": e["tool_label"] if sysname == "tool" else "",
                "match": how(e) if sysname == "tool" else "", "gem": e["v"]["gem"], "cla": e["v"]["cla"],
                "type": stype.get(u, ""), "reuse": reuse.get(u, ""),
                "fused_rank": rank_of(fs, u) if known else None,
                "bm25_rank": rank_of(bm, u) if known and tok else None,
                "dense_rank": rank_of(de, u) if known else None,
                "labelbm25_rank": rank_of(lb, u) if known and tok else None,
                "desc_words": len(desc.get(u, "").split()) if known else None, "n_alt": nalt.get(u, 0),
            })
pd.DataFrame(rows).to_csv(OUT, index=False)
print("wrote", OUT, len(rows))
