"""Link a learning outcome to ESCO skills with the benchmark's best pipeline.

This is the configuration the experiments selected, assembled for one query
at a time:

1. BM25 over labels and descriptions, stemmed, stopwords removed (exp. 05, 06)
2. EmbeddingGemma over the same text (exp. 10)
3. Weighted score fusion with the dev-tuned weight, read from experiment 13's
   own results so it cannot drift from what was measured
4. Optionally, listwise LLM reranking of the top 20 (exp. 15)

The indexes load once, so in interactive mode each further query costs only
its own retrieval.

Usage:
    python -m src.linker --lang pt "Desenvolver modelos de aprendizagem automática"
    python -m src.linker --lang en --rerank qwen3-4b-local
    python -m src.linker --lang pt --rerank deepseek
"""

from __future__ import annotations

import argparse
import re
import sys
import time
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

from src.retrieval.bm25 import (BM25Index, build_documents, get_stemmer,
                                get_stopwords, tokenize)
from src.retrieval.dense import MODELS, DenseIndex
from src.retrieval.fusion import weighted_score_fusion
from src.retrieval.llm_rerank import LLMS, apply_ranking, build_llm_reranker
from src.retrieval.rerank import rerank_at_depth

REPO_ROOT = Path(__file__).resolve().parents[1]
PROCESSED = REPO_ROOT / "data" / "processed"
RESULTS = REPO_ROOT / "results"

# The selected configuration. Changing any of these means the demo no longer
# runs the system the results describe.
VARIANT = "labels_desc"
DENSE = "embeddinggemma"
RUN_DEPTH = 200      # fusion input depth, as in experiment 13
RERANK_DEPTH = 20    # dev-selected in experiment 15 for both models
RERANK_TOP_K = 10
CANDIDATE_WORDS = 40

# Configurations selected for single course lines in experiment 18, on 123
# dev lines of 6 courses with LLM labels: provisional, and English only.
# Off unless asked for; each is a set of SkillLinker keyword options.
PROFILES = {
    # Best without a reranker (runs on a CPU) that does not lose on the
    # occupation benchmark: less BM25, plus a run scoring each skill by its
    # best-matching single label. The fixed CPU selection rule picks it under
    # both the Claude and the Gemini uniform labels (experiment 18; it was
    # names 0.2 before those labels).
    "course_lines": {"bm25_weight": 0.2, "name_weight": 0.4},
    # Best overall: Qwen3-Reranker-4B over the fused top 50 (GPU).
    "course_lines_rerank": {"bm25_weight": 0.1, "cross_rerank": "qwen3-4b",
                            "cross_depth": 50},
}

# ESCO's two concept types, used as section headings, query language first.
TYPE_HEADING = {"pt": {"skill": "Competências", "knowledge": "Conhecimentos"},
                "en": {"skill": "Skills", "knowledge": "Knowledge"}}


def fusion_weight(lang: str) -> float:
    """BM25's weight in the hybrid, as selected on dev in experiment 13."""
    path = RESULTS / "fusion_dev.csv"
    if not path.exists():
        raise SystemExit("results/fusion_dev.csv is missing; it ships with "
                         "the repository, so check the clone is complete.")
    dev = pd.read_csv(path)
    sub = dev[dev["combination"] == f"hybrid {lang}"]
    if "beta" in sub.columns:
        sub = sub[sub["beta"].isna()]
    return float(sub.loc[sub["ndcg@10"].idxmax(), "weight"])


def top_n(scores: np.ndarray, uris: np.ndarray, n: int) -> list[tuple[str, float]]:
    n = min(n, len(scores))
    idx = np.argpartition(-scores, n - 1)[:n]
    idx = idx[np.argsort(-scores[idx], kind="stable")]
    return [(uris[i], float(scores[i])) for i in idx]


def clean(text: str) -> str:
    """Make terminal input safe for the tokenisers.

    A terminal can hand Python bytes that are not valid UTF-8, for instance
    when backspace deletes half of an accented character. Python keeps such
    bytes as lone surrogates, which the Rust tokenisers reject outright. Round
    trip them back to bytes, decode properly, drop anything unrecoverable, and
    normalise so a composed and a decomposed "ç" are the same string.
    """
    text = text.encode("utf-8", "surrogateescape").decode("utf-8", "replace")
    return unicodedata.normalize("NFC", text.replace("\ufffd", "")).strip()


# A course line's enumerator ("1.4.", "C5.", "01.", "6 -", "a)", bullets) and
# cross-references to other outcomes ("(O2, O3, O4)") carry no topic and can
# match ESCO tokens in another sense ("O2" -> oxygen).
_LEAD = re.compile(r"^\s*(?:[•·▪◦\-–—*]+\s*|[A-Za-z]?\d+(?:\.\d+)+\.?\s+"
                   r"|[A-Za-z]?\d+\s*[.)\-–:]\s*|[a-zA-Z][.)]\s+)+")
_XREF = re.compile(r"\(\s*[A-Z]{1,2}\d+(?:\s*[,;/]\s*[A-Z]{0,2}\d+)*\s*\)")


def clean_line(text: str) -> str:
    """Strip a course line's numbering, bullet and outcome cross-references."""
    out = _XREF.sub(" ", _LEAD.sub("", text))
    out = re.sub(r"\s+([.,;])", r"\1", re.sub(r"\s+", " ", out)).strip(" ;:,")
    return out or text


def truncate(text: str, words: int = CANDIDATE_WORDS) -> str:
    parts = text.split()
    return " ".join(parts[:words]) + ("..." if len(parts) > words else "")


class SkillLinker:
    def __init__(self, lang: str, rerank: str | None = None,
                 device: str | None = None, *, lines: bool = False,
                 bm25_weight: float | None = None, name_weight: float = 0.0,
                 skill_groups: bool = False, cross_rerank: str | None = None,
                 cross_depth: int = 50, profile: str | None = None):
        """The keyword options are the course-line experiment (18). Left at
        their defaults the linker is exactly the selected configuration.

        lines         strip numbering, bullets and cross-references first
        bm25_weight   BM25's fusion weight instead of the dev-selected one
        name_weight   weight of a run scoring each skill by its best-matching
                      label (preferred, alt, hidden), each embedded alone;
                      the document run gets 1 - bm25_weight - name_weight
        skill_groups  also rank ESCO's skill groups (skillGroups_<lang>.csv)
        cross_rerank  a cross-encoder from RERANKERS over the top cross_depth
        profile       a name from PROFILES: its options replace the ones above
        """
        if profile is not None:
            if profile not in PROFILES:
                raise ValueError(f"unknown profile '{profile}'; expected one of {list(PROFILES)}")
            if lang != "en":
                raise ValueError("the course-line profiles were selected on English only")
            opts = {"lines": False, "bm25_weight": None, "name_weight": 0.0,
                    "skill_groups": False, "cross_rerank": None, "cross_depth": 50,
                    **PROFILES[profile]}
            lines, bm25_weight, name_weight = opts["lines"], opts["bm25_weight"], opts["name_weight"]
            skill_groups, cross_rerank = opts["skill_groups"], opts["cross_rerank"]
            cross_depth = opts["cross_depth"]
        self.profile = profile
        if lang not in ("pt", "en"):
            raise ValueError("lang must be 'pt' or 'en'")
        self.lang = lang
        other = "en" if lang == "pt" else "pt"

        texts = pd.read_parquet(PROCESSED / "texts.parquet")
        labels = pd.read_parquet(PROCESSED / "labels.parquet")
        skills = pd.read_parquet(PROCESSED / "skills.parquet")

        self.uris = np.asarray(sorted(skills["conceptUri"]))
        t = texts[(texts["language"] == lang)
                  & (texts["conceptKind"] == "skill")]
        preferred = dict(zip(t["conceptUri"], t["preferredLabel"]))
        description = dict(zip(t["conceptUri"], t["description"]))
        a = labels[(labels["language"] == lang) & (labels["labelType"] == "alt")]
        alt: dict[str, list[str]] = {}
        for uri, label in zip(a["conceptUri"], a["label"]):
            alt.setdefault(uri, []).append(label)

        o = texts[(texts["language"] == other)
                  & (texts["conceptKind"] == "skill")]
        self.label = preferred
        self.other_label = dict(zip(o["conceptUri"], o["preferredLabel"]))
        self.skill_type = dict(zip(skills["conceptUri"], skills["skillType"]))
        self.candidate = {u: truncate(f"{preferred[u]}. {description[u]}"
                                      if description.get(u) else preferred[u])
                          for u in self.uris}

        docs = build_documents(list(self.uris), preferred, alt, description,
                               VARIANT)
        self.dense = DenseIndex(MODELS[DENSE], device=device).build(
            list(self.uris), docs, lang, VARIANT)
        self.description = description
        if skill_groups:
            g = pd.read_csv(REPO_ROOT / "data" / "raw" / lang
                            / f"skillGroups_{lang}.csv")
            g = g.sort_values("conceptUri")
            g_uris = g["conceptUri"].tolist()
            g_alt = {u: str(a).split("\n") for u, a in
                     zip(g_uris, g["altLabels"]) if isinstance(a, str)}
            g_pref = dict(zip(g_uris, g["preferredLabel"]))
            g_desc = {u: d for u, d in zip(g_uris, g["description"])
                      if isinstance(d, str)}
            g_docs = build_documents(g_uris, g_pref, g_alt, g_desc, VARIANT)
            g_index = DenseIndex(MODELS[DENSE], model=self.dense.model,
                                 device=device).build(g_uris, g_docs, lang,
                                                      "skill_groups")
            self.uris = np.concatenate([self.uris, np.asarray(g_uris)])
            self.dense.uris = self.uris
            self.dense.embeddings = np.vstack([self.dense.embeddings,
                                               g_index.embeddings])
            docs = docs + g_docs
            self.label.update(g_pref)
            self.description.update(g_desc)
            self.skill_type.update({u: "skill group" for u in g_uris})
            self.candidate.update({u: truncate(f"{g_pref[u]}. {g_desc[u]}"
                                               if u in g_desc else g_pref[u])
                                   for u in g_uris})
        self.bm25 = BM25Index(list(self.uris), docs, get_stemmer(lang),
                              get_stopwords(lang))
        self.weight = fusion_weight(lang) if bm25_weight is None else bm25_weight
        self.lines = lines

        self.name_weight = name_weight
        if name_weight:
            if self.weight + name_weight > 1.0 + 1e-9:
                raise ValueError("bm25_weight + name_weight must not exceed 1")
            n = labels[(labels["language"] == lang)
                       & labels["conceptUri"].isin(set(skills["conceptUri"]))]
            n = n.sort_values(["conceptUri", "labelType", "label"])
            self.names = DenseIndex(MODELS[DENSE], model=self.dense.model,
                                    device=device).build(
                n["conceptUri"].tolist(), n["label"].tolist(), lang, "names")
            pos = {u: i for i, u in enumerate(self.uris)}
            self.name_owner = np.array([pos[u] for u in n["conceptUri"]])

        self.cross = None
        self.cross_depth = cross_depth
        if cross_rerank:
            from src.retrieval.rerank import (RERANKERS, build_reranker,
                                              resolve_device)
            self.cross = build_reranker(RERANKERS[cross_rerank],
                                        device=resolve_device(device),
                                        progress=False)
            # Experiment 14's reranker text: label and full description.
            self.cross_text = {u: f"{self.label[u]}. {self.description[u]}"
                               if self.description.get(u) else self.label[u]
                               for u in self.uris}

        self.reranker = None
        if rerank:
            spec = LLMS[rerank]
            kwargs = ({"device": device or "cuda", "batch_size": 1}
                      if spec.backend == "local" else {"max_workers": 1})
            self.reranker = build_llm_reranker(spec, **kwargs)
            if hasattr(self.reranker, "preflight"):
                self.reranker.preflight()

        self._warm_up(rerank)

    def _warm_up(self, rerank: str | None) -> None:
        """Load every model now, so query timings measure queries.

        Both models load lazily on first use, which would otherwise charge
        the first query for loading weights and initialising the GPU.
        """
        try:
            from transformers.utils import logging as hf_logging

            hf_logging.disable_progress_bar()
        except ImportError:
            pass
        self.dense.encode_queries(["warm up"])
        if self.reranker is not None and LLMS[rerank].backend == "local":
            self.reranker.rank(["warm up"], [["first", "second"]], top_k=1)

    def first_stage(self, text: str) -> list[tuple[str, float]]:
        tokens = tokenize(text, self.bm25.stemmer, self.bm25.stopwords)
        # A query made only of stopwords has no lexical signal; leaving the
        # BM25 run empty lets the dense run decide alone.
        lexical = ({"q": top_n(self.bm25.bm25.get_scores(tokens), self.uris,
                               RUN_DEPTH)} if tokens else {})
        qvec = self.dense.encode_queries([text])[0]
        dense = {"q": top_n(self.dense.scores_for(qvec), self.uris, RUN_DEPTH)}
        if not self.name_weight:
            return weighted_score_fusion([lexical, dense],
                                         [self.weight, 1.0 - self.weight])["q"]
        best = np.full(len(self.uris), -np.inf)
        np.maximum.at(best, self.name_owner, self.names.scores_for(qvec))
        names = {"q": top_n(best, self.uris, RUN_DEPTH)}
        return weighted_score_fusion(
            [lexical, dense, names],
            [self.weight, 1.0 - self.weight - self.name_weight,
             self.name_weight])["q"]

    def link(self, text: str, k: int = 10) -> tuple[list[str], dict]:
        text = clean(text)
        if self.lines:
            text = clean_line(text)
        info: dict = {}
        t0 = time.perf_counter()
        ranked = [u for u, _ in self.first_stage(text)]
        info["retrieval_s"] = time.perf_counter() - t0

        if self.cross is not None:
            cands = ranked[:self.cross_depth]
            t0 = time.perf_counter()
            scores = self.cross.score_pairs([(text, self.cross_text[c])
                                             for c in cands])
            info["cross_s"] = time.perf_counter() - t0
            ranked = rerank_at_depth(ranked, dict(zip(cands, scores)),
                                     self.cross_depth)

        if self.reranker is not None:
            cands = ranked[:RERANK_DEPTH]
            t0 = time.perf_counter()
            res = self.reranker.rank([text], [[self.candidate[c] for c in cands]],
                                     top_k=RERANK_TOP_K)[0]
            info["rerank_s"] = time.perf_counter() - t0
            info["unparsable"] = res.unparsable
            order = apply_ranking(cands, res)
            ranked = [cands[i] for i in order] + ranked[RERANK_DEPTH:]
        return ranked[:k], info

    def show(self, text: str, k: int = 10) -> None:
        uris, info = self.link(text, k)
        other_lang = "en" if self.lang == "pt" else "pt"
        # Grouped by type for reading; each keeps its overall rank, so the
        # numbering still shows how the system ordered the full list.
        for kind in ("skill", "knowledge"):
            group = [(i, u) for i, u in enumerate(uris, start=1)
                     if (self.skill_type.get(u) == "knowledge") == (kind == "knowledge")]
            if not group:
                continue
            print(f"\n  {TYPE_HEADING[self.lang][kind]} / "
                  f"{TYPE_HEADING[other_lang][kind]}")
            for i, u in group:
                print(f"  {i:>3}. {self.label.get(u, u)} / "
                      f"{self.other_label.get(u, '')}")
        timing = f"retrieval {info['retrieval_s'] * 1000:.0f} ms"
        if "rerank_s" in info:
            timing += f", reranking {info['rerank_s']:.1f} s"
            if info["unparsable"]:
                timing += " (response unusable, first-stage order kept)"
        print(f"\n  {timing}\n")


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Link a learning outcome to ESCO skills.")
    ap.add_argument("text", nargs="*",
                    help="learning outcome; omit for interactive mode")
    ap.add_argument("--lang", default="pt", choices=["pt", "en"],
                    help="language of the learning outcome")
    ap.add_argument("--rerank", choices=list(LLMS), default=None,
                    help="rerank the top 20 with an LLM")
    ap.add_argument("--profile", choices=list(PROFILES), default=None,
                    help="a configuration selected for single course lines "
                         "(experiment 18; English only)")
    ap.add_argument("-k", type=int, default=10, help="how many skills to show")
    ap.add_argument("--device", default=None)
    args = ap.parse_args()

    t0 = time.perf_counter()
    print(f"loading {args.lang} indexes"
          + (f" and {args.rerank}" if args.rerank else "") + "...")
    linker = SkillLinker(args.lang, args.rerank, args.device, profile=args.profile)
    print(f"ready in {time.perf_counter() - t0:.1f} s "
          f"(BM25 weight {linker.weight:.1f})")

    if args.text:
        linker.show(" ".join(args.text), args.k)
        return

    try:
        # Gives input() proper line editing, so backspace removes a whole
        # accented character rather than one of its bytes.
        import readline  # noqa: F401
    except ImportError:
        pass
    print("type a learning outcome and press enter; an empty line quits")
    while True:
        try:
            text = clean(input("\noutcome> "))
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not text:
            break
        try:
            linker.show(text, args.k)
        except Exception as exc:  # noqa: BLE001
            # One bad query should not end a session that took 25 s to load.
            print(f"\n  could not process that outcome: {exc}")


if __name__ == "__main__":
    sys.exit(main())