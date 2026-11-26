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
        w = csv.DictWriter(f, ["id", "course", "line", "skill", "verdict"])
        w.writeheader()
        w.writerows({"id": f"h{i:02d}", "course": "c", "line": f"line {i}", "skill": f"s{i}", "verdict": ""}
                    for i in range(n))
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


if __name__ == "__main__":
    unittest.main()
