# Gemini web labelling log

Courier: Claude Code via Claude in Chrome. Model: Auto (the only unlocked option; user chose to proceed with Auto for all 9). Input pasted as text via Windows clipboard (PowerShell Set-Clipboard, UTF-8), prompt + blank line + full chunk.

| chunk | started (local) | model | continue rounds | re-ask rounds | notes |
|---|---|---|---|---|---|
| 01 | 2026-11-26 16:54 | Auto | 0 | 0 | prompt pasted, chunk uploaded (paste capped at ~32k chars). Gemini ran its code tool to print all 200 rows, then wrote verdicts; kept only the CSV after the last header. |
| 02 | 2026-11-26 16:55 | Auto | 0 | 0 | same flow; code tool printed all 200 rows before verdicts. |
| 03 | 2026-11-26 16:56 | Auto | 0 | 0 | same flow. |
| 04 | 2026-11-26 16:57 | Auto | 0 | 0 | same flow; Gemini printed the rows in 3 code-tool batches (0-70, 70-140, 140-200). |
| 05 | 2026-11-26 16:58 | Auto | 0 | 0 | same flow. |
| 06 | 2026-11-26 16:59 | Auto | 0 | 0 | same flow; rows printed in 3 code-tool batches. |
| 07 | 2026-11-26 17:00 | Auto | 0 | 0 | same flow. |
| 08 | 2026-11-26 17:01 | Auto | 0 | 0 | same flow; rows printed in 2 batches; Gemini ran its own missing-id check in code before answering. |
| 09 | 2026-11-26 17:02 | Auto | 0 | 0 | same flow. |

Odd things:
- Pasting prompt+chunk as text was cut at ~32k chars by the Gemini input box (chunk 1 stopped mid-row u0104; nothing was sent). With the user's OK, switched to: paste prompt text, attach chunk file (pasted as a file from the clipboard). One attachment per chat, checked before sending.
- Every chat, Gemini used its code tool to read and print the rows, then hand-wrote a verdict list and returned the CSV. The copied answer includes that code and output; only the lines after the last `id,verdict` header were kept.
- One stray empty "New tab" (edge://newtab) was left outside the Claude tab group after chunk 2; the tool could not close it.
- rescore crashed after its benchmarks: Gemini's best_per_family includes `prompt title`, which parse_variant rejects (ValueError). The benchmark summary was rerun by hand from the cache without it, appended to rescore.out.
