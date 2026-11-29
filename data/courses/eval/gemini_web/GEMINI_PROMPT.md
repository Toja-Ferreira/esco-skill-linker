# Labelling instructions for Gemini (paste with each chunk)

Paste everything between the two lines below, then the whole contents of one
chunk file (`chunk_NN.csv`) underneath it. Save Gemini's answer as
`out/chunk_NN.csv` (same number) in this folder.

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

Course decision: the course plurilingual-intercultural-education trains
teachers; no other course here does.

Answer with CSV only, no commentary, no code fences, exactly one line per input
row, in the input order, with this header:

id,verdict

where id is copied exactly and verdict is one of right, borderline, wrong.
---
