# TASK.md — Current Task

## Task Name
Task 9 — LLM routing rules in /raphael

## What This Task Requires
Master has Claude and Gemini subscriptions plus one month of ChatGPT. Raphael must
know which models are available, prefer the current ones, and never pick old,
weaker or overpriced ones.
- Generic routing rules in the /raphael command (public repo: no account details).
- Plan expiry dates and the verified model list stay in per-machine memory.

## Files In Scope
- commands/raphael.md, .claude/skills/gemini-agy/SKILL.md, agents/gemini-worker.md,
  TASK.md, PROGRESS.md
- ~/.claude: commands/raphael.md, skills/gemini-agy/SKILL.md, raphael/ memory,
  agents/gemini-worker.md, agents/haiku-worker.md
  (Master's explicit instruction)

## Files Out Of Scope
- Standalone app (raphael/*.py), ~/.claude/settings.json

## Acceptance Criteria
1. Real calls confirm Opus 5.6, Sonnet 5.6, Gemini Neon and GPT Astra respond.
2. Installed and repo copies of commands/raphael.md are identical.
3. Core facts.md is under 8KB with no fact lost.
