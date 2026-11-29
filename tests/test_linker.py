"""Linker tests: line cleaning, parity of the default with commit 3645d54f,
the skill-groups flag, and the course-lines profile.

    python -m unittest discover tests

The parity and profile tests load the indexes and EmbeddingGemma (about 30 s
on a GPU); the fixtures they read are written by tests/make_parity_fixture.py
and experiments/18_course_lines.py.
"""
import json
import unittest
from pathlib import Path

from src.linker import clean_line

ROOT = Path(__file__).resolve().parents[1]
PARITY = ROOT / "tests" / "fixtures" / "parity_3645d54f.json"

_linkers: dict = {}


def linker(**kw):
    """One linker at a time: each holds its own EmbeddingGemma, and keeping
    several (plus the 4B reranker) overflows a 12 GB GPU into shared memory,
    which made one run of this suite take seven hours."""
    from src.linker import SkillLinker
    key = tuple(sorted(kw.items()))
    if key not in _linkers:
        _linkers.clear()
        import gc

        import torch
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        _linkers[key] = SkillLinker("en", **kw)
    return _linkers[key]


class CleanLine(unittest.TestCase):
    def test_numbering(self):
        for raw, want in [("1.4. How to code an algorithm", "How to code an algorithm"),
                          ("5.2 The price mechanism", "The price mechanism"),
                          ("6 - Concept of Power and Energy, Joule's Law.",
                           "Concept of Power and Energy, Joule's Law."),
                          ("01. Understand the fundamentals", "Understand the fundamentals"),
                          ("C2. Preparation of the laboratory notebook",
                           "Preparation of the laboratory notebook"),
                          ("14 - Introduction to power supplies.", "Introduction to power supplies."),
                          ("a) something", "something")]:
            self.assertEqual(clean_line(raw), want, raw)

    def test_bullets(self):
        self.assertEqual(clean_line("• Works in group, articulating tasks whenever necessary;"),
                         "Works in group, articulating tasks whenever necessary")
        self.assertEqual(clean_line("- Debate different issues"), "Debate different issues")

    def test_cross_references(self):
        self.assertEqual(
            clean_line("C5. Extraction of nucleic acids (DNA and RNA) from biological samples (O2, O3, O4)."),
            "Extraction of nucleic acids (DNA and RNA) from biological samples.")
        self.assertEqual(clean_line("C1. Review of basic concepts (O1)."), "Review of basic concepts.")

    def test_unchanged(self):
        for t in ["diode and the transistor.", "3D printing basics", "A brief history of tourism",
                  "Statistics.", "Ohm's Law", "Use software as a tool for data analysis.",
                  "Extraction of nucleic acids (DNA and RNA)"]:
            self.assertEqual(clean_line(t), t)

    def test_never_empty(self):
        self.assertEqual(clean_line("1."), "1.")


class Parity(unittest.TestCase):
    """With every option off, the top 10 equals commit 3645d54f's."""

    def test_default_matches_3645d54f(self):
        fx = json.loads(PARITY.read_text(encoding="utf-8"))
        L = linker()
        for k, text in fx["queries"].items():
            self.assertEqual(L.link(text, k=10)[0], fx["top10"][k], k)

    def test_explicit_defaults(self):
        fx = json.loads(PARITY.read_text(encoding="utf-8"))
        L = linker(lines=False, bm25_weight=None, name_weight=0.0, skill_groups=False,
                   cross_rerank=None)
        for k, text in list(fx["queries"].items())[::7]:
            self.assertEqual(L.link(text, k=10)[0], fx["top10"][k], k)


class SkillGroups(unittest.TestCase):
    LINES = ["5. The tourism market", "4. Tourist motivations", "The world of languages",
             "1.4. How to code an algorithm"]

    def test_only_with_flag(self):
        off, on = linker(), linker(skill_groups=True)
        group = lambda u: "/isced-f/" in u or on.skill_type.get(u) == "skill group"
        seen = False
        for t in self.LINES:
            self.assertFalse(any(group(u) for u in off.link(t, k=50)[0]), t)
            seen |= any(group(u) for u in on.link(t, k=50)[0])
        self.assertTrue(seen, "no skill group ranked in any top 50 with the flag on")


PROFILE_TOP3 = ROOT / "tests" / "fixtures" / "course_lines_top3.json"


class Profiles(unittest.TestCase):
    """Each course-line profile reproduces experiment 18's top 3 on the 123
    dev lines."""

    def test_course_lines(self):
        fx = json.loads(PROFILE_TOP3.read_text(encoding="utf-8"))
        L = linker(profile="course_lines")
        diff = [k for k, text in fx["lines"].items() if L.link(text, k=3)[0] != fx["course_lines"][k]]
        self.assertEqual(diff, [], f"{len(diff)} lines differ")

    def test_course_lines_rerank(self):
        """Exact, except swaps between candidates whose reranker scores are
        within TIE of each other at the same rank. The fp16 scores depend on
        which pairs share a batch (padding): the experiment scored pairs in
        other batches than the linker does, and scores moved by up to about
        0.008, which swapped near-ties on 6 of 123 lines."""
        import torch
        if not torch.cuda.is_available():
            self.skipTest("Qwen3-Reranker-4B needs a GPU")
        TIE = 0.01
        fx = json.loads(PROFILE_TOP3.read_text(encoding="utf-8"))
        L = linker(profile="course_lines_rerank")
        from src.linker import clean
        exact = 0
        for k, text in fx["lines"].items():
            got, want = L.link(text, k=3)[0], fx["course_lines_rerank"][k]
            if got == want:
                exact += 1
                continue
            q = clean(text)
            score = dict(zip(got + want, L.cross.score_pairs([(q, L.cross_text[u]) for u in got + want])))
            for r, (a, b) in enumerate(zip(got, want), 1):
                self.assertLess(abs(score[a] - score[b]), TIE, f"{k} rank {r}: {a} vs {b}")
        self.assertGreaterEqual(exact, 0.9 * len(fx["lines"]))

    def test_profile_is_off_by_default(self):
        from src.linker import SkillLinker
        import inspect
        self.assertIsNone(inspect.signature(SkillLinker).parameters["profile"].default)


if __name__ == "__main__":
    unittest.main()
