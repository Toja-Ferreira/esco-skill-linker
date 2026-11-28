# Gemini web labelling log, final test

Courier: Claude Code via Claude in Chrome, as on dev (`data/courses/eval/gemini_web/out/LOG.md`). Per chunk: a new tab and a fresh chat; model "Auto"; the prompt (`GEMINI_PROMPT.md`, between the `---` lines) pasted as text and the chunk file attached from the clipboard; one attachment, checked before sending. The answer is copied with the response's Copy button, and only the lines after its last `id,verdict` header are kept. Then `check-gemini`. No verdict is edited.

| chunk | started (local) | model | continue rounds | re-ask rounds | notes |
|---|---|---|---|---|---|
| 01 | 2026-11-27 10:21 | Auto | 0 | 0 | as on dev: Gemini read the file with its code tool, then wrote the CSV; kept the lines after the last header |
| 02 | 2026-11-27 10:22 | Auto | 0 | 0 | same flow |
| 03 | 2026-11-28 19:15 | Auto | 0 | 0 | same flow; resumed in a new session (the first attempt on 2026-11-27 was attached but never sent). The input box held a stale draft and the clipboard had been reused, so it was cleared and the prompt re-pasted (1285 chars, as for 01-02) before attaching |
| 04 | 2026-11-28 19:16 | Auto | 0 | 0 | same flow; Gemini printed the rows with its code tool, then built the verdicts as a dict in code before the CSV |
| 05 | 2026-11-28 19:17 | Auto | 0 | 0 | same flow |

Odd things:
- The run stopped after chunk 02 on 2026-11-27 (usage limit) and was resumed on 2026-11-28 in a new Claude Code session. Chunk 03's first chat was never sent; 03 was redone in a fresh chat.
- On the resumed 03, the Gemini input box first held an unrelated saved draft, and the clipboard had since been reused. The box was cleared (nothing was sent) and the prompt re-pasted. From 04 on, the box was cleared before every paste, and each paste was checked (1285 chars, the prompt's first and last words) before attaching.
