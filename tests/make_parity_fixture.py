"""Rankings of the linker at commit 3645d54f, for tests/test_linker.py.

Exports that commit's src/ next to symlinks to this checkout's data/ and
results/, runs its SkillLinker in a subprocess on the 123 course lines of
data/courses and the first 50 test occupation descriptions, and saves the
top 10 of each to tests/fixtures/parity_3645d54f.json.

    python -m tests.make_parity_fixture
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "3645d54f"
OUT = ROOT / "tests" / "fixtures" / f"parity_{COMMIT}.json"

CHILD = r'''
import json, sys
import pandas as pd
from src.linker import SkillLinker
root, out = sys.argv[1], sys.argv[2]
queries = json.load(open(out + ".queries"))
L = SkillLinker("en")
json.dump({k: L.link(t, k=10)[0] for k, t in queries.items()}, open(out, "w"), indent=0)
'''


def queries() -> dict[str, str]:
    import pandas as pd
    out = {}
    for p in sorted((ROOT / "data" / "courses" / "esco-tool").glob("*.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        for i, l in enumerate(x for x in c["lines"] if not x["noise"]):
            out[f"line|{c['course']}|{i}"] = l["line"]
    splits = pd.read_csv(ROOT / "data" / "benchmark" / "splits.csv")
    t = pd.read_parquet(ROOT / "data" / "processed" / "texts.parquet")
    t = t[(t.language == "en") & (t.conceptKind == "occupation")]
    desc = dict(zip(t.conceptUri, t.description))
    for q in splits.loc[splits.split == "test", "conceptUri"].tolist()[:50]:
        out[f"occupation|{q}"] = desc[q]
    return out


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        subprocess.run(f"git -C {ROOT} archive {COMMIT} src | tar -x -C {tmp}", shell=True, check=True)
        for d in ("data", "results"):
            (tmp / d).symlink_to(ROOT / d)
        q = queries()
        res = tmp / "out.json"
        Path(str(res) + ".queries").write_text(json.dumps(q), encoding="utf-8")
        subprocess.run([sys.executable, "-c", CHILD, str(tmp), str(res)], cwd=tmp, check=True)
        ranked = json.loads(res.read_text(encoding="utf-8"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"commit": COMMIT, "queries": q, "top10": ranked}, indent=0),
                   encoding="utf-8")
    print(f"{OUT}: {len(ranked)} queries")


if __name__ == "__main__":
    main()
