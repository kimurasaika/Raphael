---
name: gemini-agy
description: Delegate work to Google Gemini through the Antigravity CLI (agy) as a sub-agent. Use when the user says "ให้ Gemini ...", "use Gemini/Antigravity/agy", or for bulk reading/summarizing of long files (transcripts, subtitles, logs, docs) where offloading saves Claude tokens; also to check Gemini quota.
---

# Gemini sub-agent via Antigravity CLI

Binary: `agy` on PATH (home PC: `E:/tools/agy/bin/agy.exe`). Log in once per machine with Master's Google AI Pro account. If a call says "Authentication required", ask Master to run `! agy login` (on Windows use the bash path form; backslashes break in `!`).

Google's ToS (Varun Mohan, 1 Dec 2026) allows calling the AGY harness from other harnesses. Do not proxy its models as an API backend for Claude Code.

## Run one task (headless)

```bash
cd <folder with the input files>
timeout 900 agy -p "<prompt>" \
  --model gemini-4-neon-medium --mode plan --print-timeout 840s > out.md 2> out.err
```

- `--mode plan` keeps it read-only. Also say in the prompt: "ห้ามแก้ไขหรือสร้างไฟล์ใดๆ ตอบในคำตอบเท่านั้น".
- It reads files in the working directory itself, so give it file names, not file contents. Use `--add-dir` for other folders.
- Other flags: `--output-format json`, `--json-schema <file|json>`, `--effort`.
- Models: `agy models`. Defaults: `gemini-4-neon-medium` for summaries. Use `-high` for hard reasoning, `-low` for trivial work. Use `gemini-4-neon-*` only: do not pick the other Gemini families, `gemini-pro-orchestrator-neon`, or the older Claude Opus/Sonnet 5.5 also listed there, unless Master names one.
- `gemini-4-neon-xhigh` is for audits and the hardest reasoning. It is slow (about 4 minutes for a 14 KB prompt): give it the full timeout, run it in the background, and split big jobs.
- `no output produced — a tool required the "command" permission`: Neon tried to run a shell command. Do not skip permissions. For small inputs, put the numbered file contents in the prompt and say "ห้ามเรียกใช้เครื่องมือใดๆ" (prompt under about 30 KB on Windows).
- Parallel: about 6 at once is fine, e.g. `xargs -P 6 -n 1 ./run.sh < todo.txt`. Run long batches with run_in_background.

## Rules

- Gemini output is a draft. Before reporting it to Master, check key claims, quotes and timestamps against the source (grep the file).
- Tell it "ห้ามแต่งเรื่องที่ไม่มีในต้นฉบับ" and ask for timestamps and direct quotes, so its output can be verified.
- Keep decisions, edits to Master's files and final answers on the Claude side.

## Quota

- `agy usage` reports the 5-hour and weekly percentage left for Gemini and for Claude/GPT.
- Optional: a Claude Code status line can show it (home PC: `E:/tools/agy/statusline.js`).
- If Gemini's 5-hour quota drops below 15%, warn Master before starting big batches.

