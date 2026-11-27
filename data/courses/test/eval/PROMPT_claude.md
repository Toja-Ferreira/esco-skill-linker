# Prompt given to each Claude subagent (final test)

Verbatim. The dev prompt (`data/courses/eval/PROMPT_claude.md`) with the test set's course
decision after the rule; each subagent got it with `{files}` replaced by its own batch files.

---
You are labelling candidate ESCO skills for single lines of university course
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

Course decision: None of these courses trains teachers.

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
---

| Subagent | `{files}` |
|---|---|
| 1 | /home/toja/esco-skill-linker/data/courses/test/eval/claude/batch_01.csv, /home/toja/esco-skill-linker/data/courses/test/eval/claude/batch_02.csv, /home/toja/esco-skill-linker/data/courses/test/eval/claude/batch_03.csv |
| 2 | /home/toja/esco-skill-linker/data/courses/test/eval/claude/batch_04.csv, /home/toja/esco-skill-linker/data/courses/test/eval/claude/batch_05.csv, /home/toja/esco-skill-linker/data/courses/test/eval/claude/batch_06.csv |
| 3 | /home/toja/esco-skill-linker/data/courses/test/eval/claude/batch_07.csv, /home/toja/esco-skill-linker/data/courses/test/eval/claude/batch_08.csv, /home/toja/esco-skill-linker/data/courses/test/eval/claude/batch_09.csv |
