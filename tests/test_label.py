"""The human-check labelling loop: key presses -> verdicts, back and relabel,
resume, atomic save, and the answers file is never read.

    python -m unittest tests.test_label
"""
import csv
import importlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

exp = importlib.import_module("experiments.18_course_lines")


def sheet(dir, n=4):
    p = Path(dir) / "human_check.csv"
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["id", "course", "line", "skill", "definition", "verdict"])
        w.writeheader()
        w.writerows({"id": f"h{i:02d}", "course": "c", "line": f"line {i}", "skill": f"s{i}",
                     "definition": f"what skill {i} means" if i else "", "verdict": ""} for i in range(n))
    return p


def run(p, presses):
    it = iter(presses)
    shown = []
    with mock.patch.object(Path, "read_text", side_effect=AssertionError("read a file")):
        res = exp.label(SimpleNamespace(sheet=str(p)), key=lambda: next(it),
                        out=lambda *a, **k: shown.append(" ".join(map(str, a))))
    return res, [r["verdict"] for r in exp.read_sheet(p)], "\n".join(shown)


class Label(unittest.TestCase):
    def test_keys_back_relabel_resume(self):
        with tempfile.TemporaryDirectory() as d:
            p = sheet(d)
            # right, borderline, back, relabel row 2 as wrong, quit
            (done, skipped), v, shown = run(p, ["1", "2", "b", "3", "q"])
            self.assertEqual(v, ["right", "wrong", "", ""])
            self.assertEqual(done, 2)
            self.assertIn("current: borderline", shown)
            self.assertNotIn("h0", shown)  # ids are not shown
            self.assertIn("what skill 1 means", shown)
            self.assertIn("(no ESCO description)", shown)  # row 0 has none
            # resume at row 3; skip it, label row 4, then the loop ends
            (done, skipped), v, shown = run(p, ["s", "1"])
            self.assertIn("3/4", shown)
            self.assertNotIn("1/4", shown)
            self.assertEqual(v, ["right", "wrong", "", "right"])
            self.assertEqual((done, skipped), (3, 1))
            # resume again: the skipped row comes first
            (done, skipped), v, _ = run(p, ["2", "q"])  # then row 4 shows again (already labelled): quit
            self.assertEqual(v, ["right", "wrong", "borderline", "right"])
            self.assertEqual(done, 4)
            self.assertFalse(list(Path(d).glob("*.tmp")))

    def test_save_is_atomic(self):
        with tempfile.TemporaryDirectory() as d:
            p = sheet(d)
            with mock.patch("os.replace", side_effect=OSError("disk")):
                with self.assertRaises(OSError):
                    run(p, ["1"])
            self.assertEqual([r["verdict"] for r in exp.read_sheet(p)], ["", "", "", ""])


class GeminiCheck(unittest.TestCase):
    def test_check_answer(self):
        with tempfile.TemporaryDirectory() as d:
            chunk, out = Path(d) / "chunk_01.csv", Path(d) / "out.csv"
            chunk.write_text("id,course,line,skill,definition\ng0001,c,l,s,x\ng0002,c,l,s,x\ng0003,c,l,s,x\n")
            out.write_text("```csv\nid,verdict\ng0002,right\ng0001,Wrong\ng0003,borderline\n```\n")
            self.assertEqual(exp.check_answer(chunk, out), [])
            out.write_text("id,verdict\ng0001,right\ng0001,right\ng0009,maybe\nNote: done,\n")
            errs = "\n".join(exp.check_answer(chunk, out))
            for want in ("4 rows, expected 3", "2 missing ids", "2 extra ids", "1 duplicated", "2 rows with an invalid"):
                self.assertIn(want, errs)


class Variants(unittest.TestCase):
    def test_every_scored_variant_parses(self):
        """rescore benchmarks winners and best-per-family picks, which can be
        any variant of ours (not the tool): all must parse."""
        import json
        names = list(json.loads(exp.EVAL_KEY.read_text(encoding="utf-8")))
        ours = [v for v in names if not v.startswith("tool")]
        self.assertIn("prompt title", ours)
        for v in ours:
            exp.parse_variant(v)
        self.assertEqual(exp.parse_variant("prompt sts")["prompt"], "sts")
        self.assertEqual(exp.parse_variant("bm25 0.2, names 0.4, clean")["name_weight"], 0.4)


if __name__ == "__main__":
    unittest.main()
