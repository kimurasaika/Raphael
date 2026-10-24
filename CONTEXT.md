# CONTEXT.md — Architecture Reference

## Project Overview
Personal Jarvis-style CLI assistant for a single user on Windows 11. Chat agent
with a fixed persona that answers questions, runs local shell commands, reads
and writes files, searches the web, and remembers user facts across sessions.
Delegates to sub-agents (verifier, researcher, memory-curator).
Runs entirely on the user's Claude Pro subscription via Claude Code login —
no API key, no pay-per-use billing.

## Tech Stack
Runtime:           Python 3.12.10 (Windows 11)
Framework:         claude-agent-sdk 0.2.152 (drives Claude Code)
Database:          None — filesystem memory (memory/facts.md), logs/*.jsonl
External Services: None beyond Claude subscription; web via SDK WebSearch/WebFetch
Deployment:        Local machine, launched from terminal

## Core Modules

**raphael/persona.py**
- Purpose: Raphael identity, planning/verification, delegation, skill-learning
  and memory rules — the system prompt text.
- Depends on: nothing.
- Danger zones: single source of persona truth — edits change agent character.

**raphael/agents.py**
- Purpose: sub-agent definitions (AgentDefinition) passed as `agents=`.
  verifier (read-only, sonnet), researcher (web, writes research/, haiku),
  memory-curator (edits memory/facts.md, haiku).
- Depends on: claude-agent-sdk.
- Danger zones: verifier must stay unable to edit files, or it can "fix" what it checks.

**raphael/memory.py**
- Purpose: load memory/facts.md into system prompt; create it if missing.
- Depends on: filesystem only.
- Danger zones: memory file holds personal user data; never delete blindly.

**raphael/main.py**
- Purpose: CLI loop; persistent ClaudeSDKClient session; streams Raphael's own
  text (sub-agent text hidden); `run_turn` records a rewind checkpoint per
  message and logs usage to logs/usage.jsonl; `/plan` `/undo` `/cost` `/help`;
  `--continue` resumes; memory curation on exit.
- Depends on: persona.py, agents.py, memory.py, claude-agent-sdk.
- Danger zones: auth relies on Claude Code login; must not inject API keys.
  `/undo` needs `enable_file_checkpointing` + `replay-user-messages`.

**tests/**
- smoke_test.py (persona), subagent_test.py (verifier called),
  features_test.py (/undo, /plan, usage log), run_evals.py + evals/cases.json
  (LLM-judge rubric; results in logs/evals.jsonl).

## Off-Limits Zones
No explicit off-limits zones. Defer to AGENTS.md Hard Constraints.
