"""Experiment 19: ESCOX's raw outputs (docs/experiments/19_escox_plan.md, sections 1 and 3).

Runs in ESCOX's own venv (PyPI esco-skill-extractor 0.1.18), not this repository's:

    ~/.venvs/escox/bin/python experiments/19_escox_run.py test     # -> data/courses/escox/test_escox.json
    ~/.venvs/escox/bin/python experiments/19_escox_run.py dev

Reads the lines written by `python -m experiments.19_escox lines` (data/courses/escox/{set}_lines.json).
For each line: ESCOX's own fragments, its top 3 by score (a skill's score is its highest cosine over the
line's fragments, ESCOX's model and skill embeddings, threshold ignored), and its native `get_skills`
output at 0.6 (the package default) and 0.8. Only numpy is needed to import this file (the tests do).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "courses" / "escox"
TOP = 3
THRESHOLDS = (0.6, 0.8)


def top_by_score(frag_emb: np.ndarray, skill_emb: np.ndarray, k: int = TOP) -> list[tuple[int, float]]:
    """(skill index, score) of the k best skills, a skill's score being its highest cosine over the
    fragments (rows of frag_emb; both sides normalised). Ties keep the skill order (stable sort).
    No fragment -> no skill."""
    if len(frag_emb) == 0:
        return []
    score = (frag_emb @ skill_emb.T).max(axis=0)
    order = np.argsort(-score, kind="stable")[:k]
    return [(int(i), float(score[i])) for i in order]


def main() -> None:
    import torch
    from esco_skill_extractor import SkillExtractor
    from importlib.metadata import version

    which = sys.argv[1]
    lines = json.loads((OUT / f"{which}_lines.json").read_text(encoding="utf-8"))
    x = SkillExtractor()                                   # package defaults: all-MiniLM-L6-v2, 0.6
    skills = x._skill_embeddings.float().cpu().numpy()
    ids = x._skill_ids
    out = {}
    for ln in lines:
        frags = x._texts_to_tokens([ln["text"]])[0]
        emb = (x._model.encode(frags, normalize_embeddings=True, convert_to_tensor=True, device=x.device)
               .float().cpu().numpy() if frags else np.zeros((0, skills.shape[1])))
        top = top_by_score(emb, skills)
        out[f"{ln['course']}|{ln['line']}"] = {"fragments": frags,
                                                "top3": [[str(ids[i]), round(s, 6)] for i, s in top]}
    for t in THRESHOLDS:
        x.skills_threshold = t
        native = x.get_skills([ln["text"] for ln in lines])
        for ln, got in zip(lines, native):
            out[f"{ln['course']}|{ln['line']}"][f"native_{t}"] = got
    meta = {"package": "esco-skill-extractor", "version": version("esco-skill-extractor"),
            "model": x.model_name, "default_threshold": 0.6, "thresholds_run": list(THRESHOLDS),
            "skills": len(ids), "device": x.device, "torch": torch.__version__,
            "sentence_transformers": version("sentence-transformers"), "lines": len(lines)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{which}_escox.json").write_text(json.dumps({"meta": meta, "lines": out}, indent=1),
                                            encoding="utf-8")
    print(f"{which}: {len(lines)} lines -> {OUT / f'{which}_escox.json'}")


if __name__ == "__main__":
    main()
