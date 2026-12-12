# ESCOX baseline: overnight status (12 Dec 2026)

**Stopped early: the session's usage limit was reached.** Nothing is labelled or scored yet, so there are
no headline numbers.

## Done (branch `escox-baseline`, from `e90409f`, the head of `course-lines`)
- `5baf4b4`: plan, `docs/experiments/19_escox_plan.md`, committed and pushed before any scored run.
- Next commit: `experiments/19_escox.py` (lines, prep, check, merge, score, agree), `experiments/19_escox_run.py`
  (runs in the ESCOX venv), the input lines and ESCOX's raw outputs for test (108 lines) and dev (123 lines):
  `data/courses/escox/{test,dev}_lines.json` and `{test,dev}_escox.json` (top 3 with scores, fragments,
  native output at 0.6 and 0.8).
- ESCOX: PyPI `esco-skill-extractor` 0.1.18, MIT, model all-MiniLM-L6-v2 (revision 1110a243), in its own venv
  at `~/.venvs/escox`. Its 13,939 skill URIs are exactly the linker's ESCO v1.2.1 skills, so no URI is unmatched.
- **Correction to the brief:** the package's default threshold is **0.6**, not 0.8. Both are run (plan, section 3).

## Left to do, in order
1. `.venv/bin/python -m experiments.19_escox prep test`: builds the blind pool, batches, key and prompt.
2. Blind Claude subagents label `data/courses/escox/test/claude/batch_NN.csv`, 3 batches each, using
   `data/courses/escox/test/PROMPT_claude.md`. Then run `check`, `merge`, `score` and `agree` for test.
3. Repeat for dev if wanted. Then write `tests/test_19_escox.py` (not written yet) and
   `docs/experiments/19_escox_results.md`.
4. This repo has no GitHub Actions, so "CI" means running `python -m unittest` locally.

## BibTeX (from the repository's citation; the article page itself couldn't be read)
@article{kavargyris2025escox,
  author  = {Kavargyris, Dimitrios Christos and Georgiou, Konstantinos and Papaioannou, Eleanna and
             Petrakis, Konstantinos and Mittas, Nikolaos and Angelis, Lefteris},
  title   = {{ESCOX}: A tool for skill and occupation extraction using {LLMs} from unstructured text},
  journal = {Software Impacts},
  year    = {2025},
  pages   = {100772},
  doi     = {10.1016/j.simpa.2025.100772}
}
The volume is unknown, and whether the paper cites this exact repository and version isn't verified.
