# TASK.md — Current Task

## Task Name
Task 8 — Agent upgrade: sub-agents, checkpoints, cost log, plan mode, memory curator, skill learning, evals

## What This Task Requires
Master asked to close the gaps found by comparing Raphael with open-source agents
(Anthropic multi-agent research, Letta, OpenAI Agents SDK, Hermes, OpenCode/Cline/Aider).
Guardrails (permission hooks) and sandbox are explicitly out of scope for now.
- Sub-agents: `verifier` (done earlier this session), `researcher` (parallel, writes
  findings to research/, returns path), `memory-curator` (compresses facts.md).
- Persona: planning + verification rules, effort scaling, delegation brief format,
  skill learning (offer to save reusable procedures as skills, ask Master first).
- main.py: `--continue` resumes last session; file checkpointing + `/undo`;
  per-turn cost/usage log to logs/usage.jsonl + max_turns/max_budget_usd caps + `/cost`;
  `/plan` toggles read-only plan mode; memory curation on exit when facts.md is large.
- Evals: tests/evals/cases.json + tests/run_evals.py with an LLM-judge rubric.

## Files In Scope
- raphael/agents.py (new), raphael/persona.py, raphael/main.py
- tests/subagent_test.py (new), tests/run_evals.py (new), tests/evals/cases.json (new)
- .gitignore, README.md, CONTEXT.md, PROGRESS.md, TASK.md

## Files Out Of Scope
- ~/.claude (global /raphael memory changes need Master's separate approval)
- Guardrail / permission hooks, sandbox

## Acceptance Criteria
1. `python tests/smoke_test.py` exits 0.
2. `python tests/subagent_test.py` exits 0 (verifier called via Agent tool).
3. `python -c "import raphael.main"` succeeds; `/plan`, `/undo`, `/cost` handled in chat loop.
4. `python tests/run_evals.py --limit 2` runs end to end and prints judge scores.
