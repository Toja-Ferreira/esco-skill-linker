"""Experiment 19 (ESCOX baseline): URI matching, ESCOX's ranking, the blind pool, merging labels back and
P@3, on small hand-made cases. No network, no models.

    python -m unittest tests.test_19_escox
"""
import csv
import importlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np

ex = importlib.import_module("experiments.19_escox")
run = importlib.import_module("experiments.19_escox_run")

U = [f"http://data.europa.eu/esco/skill/u{i}" for i in range(6)]
INFO = {u: (f"skill {i}", f"what skill {i} means", "") for i, u in enumerate(U)}
LINES = [{"course": "c1", "line": 0, "text": "line zero"}, {"course": "c2", "line": 0, "text": "line one"}]
# rerank and tool share U[0] on c1|0, so the pool holds it once
TOP = {"rerank": {"c1|0": [U[0], U[1], U[2]], "c2|0": [U[3], U[4], U[5]]},
       "tool": {"c1|0": [U[0], U[3]], "c2|0": [U[3]]},
       "escox": {"c1|0": [U[4], U[5], U[0]], "c2|0": [U[1], U[2], U[0]]}}


class UriMatching(unittest.TestCase):
    def test_known_uris_are_kept_and_others_marked(self):
        self.assertEqual(ex.match_uri(U[0], set(U)), U[0])
        self.assertEqual(ex.match_uri("http://x/old", set(U)), "unmatched:http://x/old")


class Ranking(unittest.TestCase):
    def test_a_skill_scores_its_best_fragment_and_ties_keep_the_skill_order(self):
        frags = np.array([[1.0, 0, 0], [0, 1.0, 0]])
        skills = np.array([[0, 0, 1.0], [0, 1.0, 0], [1.0, 0, 0], [0.6, 0.8, 0]])
        self.assertEqual(run.top_by_score(frags, skills), [(1, 1.0), (2, 1.0), (3, 0.8)])

    def test_no_fragment_gives_no_skill(self):
        self.assertEqual(run.top_by_score(np.zeros((0, 3)), np.eye(3)), [])


class Pool(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.patch = mock.patch.multiple(ex, OUT=self.dir, systems=lambda which, known: TOP,
                                         lines_of=lambda which: LINES)
        self.patch.start()
        self.info = mock.patch.object(ex.exp, "concept_info", return_value=INFO)
        self.info.start()

    def tearDown(self):
        self.patch.stop()
        self.info.stop()

    def prep(self):
        ex.prep(SimpleNamespace(set="dev", escox_skills=""))
        sheets = sorted((self.dir / "dev" / "claude").glob("batch_[0-9][0-9].csv"))
        rows = [r for s in sheets for r in csv.DictReader(open(s, encoding="utf-8"))]
        key = json.loads((self.dir / "dev" / "pool.key.json").read_text(encoding="utf-8"))
        return sheets, rows, key

    def test_each_line_and_skill_once_with_no_system_rank_or_score_and_the_key_apart(self):
        sheets, rows, key = self.prep()
        pairs = {(k, u) for v in TOP.values() for k, us in v.items() for u in us}
        self.assertEqual(len(rows), len(pairs))                          # deduplicated: 12 distinct, not 15 listed
        self.assertEqual(len(rows), 12)
        self.assertEqual(list(rows[0]), ["id", "course", "line", "skill", "definition"])
        flat = json.dumps(rows)
        for word in ("rerank", "tool", "escox", "rank", "score", "skill_id", "http://"):
            self.assertNotIn(word, flat)                                 # nothing that names a system or a URI
        self.assertEqual(set(key), {r["id"] for r in rows})
        self.assertEqual({(f"{k['course']}|{k['line']}", k["skill_id"]) for k in key.values()}, pairs)
        self.assertTrue(all(s.parent != self.dir / "dev" for s in sheets))   # the key isn't in the batch folder
        self.assertEqual(rows[0]["definition"].split()[0], "what")       # the full definition

    def test_the_order_is_shuffled_but_the_same_every_time(self):
        _, rows, key = self.prep()
        order = [(key[r["id"]]["course"], key[r["id"]]["skill_id"]) for r in rows]
        self.assertNotEqual(order, sorted(order))
        _, again, key2 = self.prep()
        self.assertEqual(rows, again)
        self.assertEqual(key, key2)

    def test_labels_come_back_to_every_system_that_listed_the_row(self):
        _, rows, key = self.prep()
        verdict = {U[0]: "right", U[1]: "borderline", U[2]: "wrong", U[3]: "right", U[4]: "wrong", U[5]: "wrong"}
        for sheet in sorted((self.dir / "dev" / "claude").glob("batch_[0-9][0-9].csv")):
            with open(sheet.with_name(sheet.stem + ".labels.csv"), "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["id", "verdict"])
                for r in csv.DictReader(open(sheet, encoding="utf-8")):
                    w.writerow([r["id"], verdict[key[r["id"]]["skill_id"]]])
        ex.check(SimpleNamespace(set="dev"))
        ex.merge(SimpleNamespace(set="dev"))
        lab = ex.round_labels("dev")
        self.assertEqual(lab[("c1", 0, U[0])][ex.RATER], "right")      # shared by rerank and the tool
        pc = ex.exp.counts(TOP, lab, "tool", ex.RATER, "lenient")
        self.assertEqual(pc["c1"].tolist(), [1, 1, 2, 2])               # both of the tool's c1 items right

    def test_a_missing_label_is_refused(self):
        _, rows, key = self.prep()
        sheet = sorted((self.dir / "dev" / "claude").glob("batch_[0-9][0-9].csv"))[0]
        sheet.with_name(sheet.stem + ".labels.csv").write_text("id,verdict\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            ex.check(SimpleNamespace(set="dev"))


class Precision(unittest.TestCase):
    """P@3 is hits over the items listed, pooled over lines; lenient counts borderline."""
    LAB = {("c1", 0, U[0]): "right", ("c1", 0, U[1]): "borderline", ("c1", 0, U[2]): "wrong",
           ("c1", 0, U[3]): "right", ("c1", 0, U[4]): "wrong", ("c1", 0, U[5]): "wrong",
           ("c2", 0, U[3]): "right", ("c2", 0, U[4]): "borderline", ("c2", 0, U[5]): "wrong",
           ("c2", 0, U[1]): "wrong", ("c2", 0, U[2]): "wrong", ("c2", 0, U[0]): "wrong"}

    def value(self, rows, rule, metric, what):
        return next(r for r in rows if (r["rule"], r["metric"], r["what"]) == (rule, metric, what))

    def test_known_answers(self):
        lab = {k: {ex.RATER: v} for k, v in self.LAB.items()}
        rows = ex.table(TOP, lab, ex.RATER)
        # rerank: c1 right, borderline, wrong; c2 right, borderline, wrong -> lenient 4/6, strict 2/6
        self.assertAlmostEqual(self.value(rows, "lenient", "P@3", "rerank")["value"], 4 / 6)
        self.assertAlmostEqual(self.value(rows, "strict", "P@3", "rerank")["value"], 2 / 6)
        # tool lists 3 items: c1 right, right; c2 right -> 3/3 either way
        self.assertAlmostEqual(self.value(rows, "lenient", "P@3", "tool")["value"], 1.0)
        # escox: c1 wrong, wrong, right; c2 wrong, wrong, wrong -> 1/6; its rank 1 is never right
        self.assertAlmostEqual(self.value(rows, "lenient", "P@3", "escox")["value"], 1 / 6)
        self.assertAlmostEqual(self.value(rows, "lenient", "P@1", "escox")["value"], 0.0)
        d = self.value(rows, "lenient", "P@3", "rerank - escox")
        self.assertAlmostEqual(d["value"], 4 / 6 - 1 / 6)
        self.assertLessEqual(d["ci_low"], d["value"])
        self.assertGreaterEqual(d["ci_high"], d["value"])

    def test_an_unlabelled_row_stops_the_scoring(self):
        lab = {k: {ex.RATER: v} for k, v in self.LAB.items() if k != ("c2", 0, U[0])}
        with self.assertRaises(SystemExit):
            ex.table(TOP, lab, ex.RATER)

    def test_the_subset_is_the_lines_where_escox_returns_a_skill(self):
        raw = {"c1|0": {"native_0.6": [U[0]], "native_0.8": []}, "c2|0": {"native_0.6": [], "native_0.8": []}}
        self.assertEqual(ex.returned(raw, 0.6), ["c1|0"])
        self.assertEqual(ex.returned(raw, 0.8), [])
        lab = {k: {ex.RATER: v} for k, v in self.LAB.items()}
        one = {s: {"c1|0": TOP[s]["c1|0"][:1]} for s in ex.ORDER}
        rows = ex.table(one, lab, ex.RATER)
        # top 1 on c1|0: rerank U0 right, tool U0 right, escox U4 wrong
        self.assertAlmostEqual(self.value(rows, "strict", "P@1", "rerank - escox")["value"], 1.0)
        self.assertAlmostEqual(self.value(rows, "lenient", "P@1", "tool")["value"], 1.0)

    def test_the_draws_are_experiment_18s(self):
        a, b = ex.draws(["a", "b", "c"]), ex.draws(["a", "b", "c"])
        self.assertEqual(len(a), 2000)
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
