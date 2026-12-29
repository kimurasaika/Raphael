# Raphael

Personal CLI assistant with the persona of Raphael (Tensei Shitara Slime Datta Ken),
built on the Claude Agent SDK. Runs on a Claude Pro/Max subscription via Claude Code
login — no API key, no pay-per-use billing. Replies are tuned for low output-token
usage (lean-answer rules built into the persona).

## Capabilities
- Multi-turn chat with a fixed persona
- Runs local shell commands, reads/writes/edits files
- Web search and fetch
- Long-term memory across sessions
- Ayanokoji strategic execution protocol loaded as a project skill
  (`.claude/skills/ayanokoji/`)
- Explains work to other people as interactive architecture / workflow /
  sequence / data-flow / lifecycle diagrams (standalone HTML, light/dark,
  PNG/SVG export) via the bundled **archify** skill (`.claude/skills/archify/`)
- Sub-agents (`raphael/agents.py`): **verifier** checks finished work independently
  (read-only, PASS/FAIL with evidence), **researcher** runs in parallel and writes
  findings to `research/`, **memory-curator** compresses `memory/facts.md`
- Plans multi-step tasks (TodoWrite), scales effort to the task, and offers to save
  reusable procedures as project skills (asks first)
- Standalone app extras: resume the last session, `/undo` file changes, `/plan`
  read-only mode, per-message usage log, evals with an LLM judge

## How the agent works (standalone app)

```mermaid
flowchart LR
    M[Master] -->|message| R[Raphael<br/>main agent]
    R -->|"plan (TodoWrite) if > 2 steps"| R
    R -->|"2-5 parallel briefs"| RS[researcher x N<br/>haiku, web]
    RS -->|"research/*.md paths"| R
    R -->|Write / Edit| F[(files)]
    R -->|"after any change"| V[verifier<br/>sonnet, read-only]
    V -->|PASS / FAIL + evidence| R
    R -->|"final answer"| M
    R -.->|on exit, if large| C[memory-curator<br/>haiku]
    C -.-> MEM[(memory/facts.md)]
```

- **Raphael combines the results.** Researchers write findings to files and
  return only the paths, so nothing gets lost being passed back through the
  main agent. Raphael reads them and writes the answer.
- **Verification is enforced in code, not only asked for in the prompt.** In
  evals Raphael sometimes skipped the verifier. Now, if a message used
  Write/Edit without `Agent(verifier)`, `run_turn` sends one follow-up telling
  it to verify. A `PreToolUse` hook also forces `run_in_background: False` on
  every sub-agent call. Without it the CLI ran the verifier in the background,
  and Raphael reported "done" before the verdict arrived.
- **Effort scaling** comes from the persona. A simple fact gets no
  sub-agents. Comparing options gets 2–4 researchers, and broad research up
  to 5.
- **Skill learning:** after a multi-step task passes verification, Raphael
  offers to save the procedure as `.claude/skills/<name>/SKILL.md`. It writes
  the file only if you say yes.

Known limits: files created through Bash redirection skip the verify
follow-up (the persona asks Raphael to use Write/Edit instead), and the eval
judge can't see the code, so it may mark correct code-specific claims as
"unverifiable".

Design references: Anthropic's
[multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
(orchestrator + parallel sub-agents, brief format, effort scaling, LLM-judge
evals), [Letta](https://docs.letta.com/guides/agents/architectures/memgpt)
(core vs archival memory, sleep-time memory agent),
[OpenAI Agents SDK](https://pypi.org/p/openai-agents) (sessions, tracing),
[Hermes Agent](https://hermes-agent.nousresearch.com/docs) (skills learned
from experience), and OpenCode / Cline / Aider (plan mode, checkpoints).

## Why Raphael (strengths, trade-offs, use cases)

Raphael is two layers stacked: a **roleplay persona** (identity, tone, terse
"Answer."/"Report." style) plus the **Ayanokoji strategic execution protocol**
(structured intake, four scaffold files, verification gates) for real project
work. Neither layer alone is that special — combined, they make Raphael good
at *sustained, disciplined project work across sessions*, not casual chat.

### Strengths
- **Decisive, low-noise answers.** Token-economy rules built into the persona
  cut preamble, restating, and filler — good when you want the conclusion,
  not a essay.
- **Cross-session project memory.** Ayanokoji's PROGRESS.md/TASK.md/CONTEXT.md
  mean a new session picks up exactly where the last one left off — what was
  tried, what failed, what's still open — instead of re-deriving context.
- **Discipline on scope.** Ayanokoji forces "files in scope" before writing
  code, and a verification gate before marking anything done. Fewer silent
  half-finished changes.
- **Independent verification.** A separate read-only verifier checks work
  against your original request before Raphael says "done". It never grades
  its own work.
- **Two invocation modes for two needs.** `/raphael` for quick cross-project
  convenience; the standalone app when you want an isolated session with its
  own tool permissions.
- **Subscription-based, not pay-per-use.** Runs on Claude Pro/Max login — cost
  is quota, not per-token billing.
- **Full local tool access.** Bash, file read/write, web search/fetch — it
  can actually execute work, not just describe it.

### Trade-offs
- **Persona can feel rigid for casual chat.** "Answer."/"Master" framing is
  built for decisive work, not open-ended brainstorming or small talk — say
  so explicitly if you want plain, unstyled replies.
- **Ayanokoji overhead isn't worth it for trivial asks.** The intake →
  scaffold → verify flow is for multi-session projects; a one-line question
  doesn't need four files.
- **Memory is markdown files, not a knowledge base.** `/raphael` splits it
  into a small core plus per-project archive files, which keeps session
  start cheap — but lookup is "open the right file", not search, so it
  won't scale to hundreds of projects or fast structured queries.
- **No guardrails yet.** The standalone app auto-accepts edits and Bash
  without asking. Use it only on a machine and folders you trust.
- **`/raphael` isn't isolated.** It runs inside your current Claude Code
  session and inherits its tool permissions — for a hard permission boundary,
  use the standalone app instead.
- **Single-user by design.** No multi-tenant memory separation; everything
  under one Master.

### Use cases where it shines
- Ongoing personal coding projects spanning many sessions — refactors,
  feature builds, anything where "what did we already try and why did it
  fail" matters.
- Repeated project bootstrapping — Ayanokoji's intake-then-scaffold flow is
  built exactly for "start a new thing correctly the first time."
- Quick technical Q&A where you want the answer first, reasoning only if
  asked.
- Research/synthesis tasks combining web search with local file work, with a
  consistent, trustworthy tone across the session.

### Where a plain assistant is a better fit
- Casual conversation, exploratory brainstorming, or creative writing — the
  terse "Answer." style actively fights against open-ended ideation.
- One-off questions with no follow-up — the scaffold/memory machinery adds
  nothing there.
- Multi-user or team settings — Raphael's memory and persona assume one
  Master.

## Two ways to use Raphael

| Mode | How | Runs where | Memory |
|---|---|---|---|
| **`/raphael` slash command** (recommended, quick) | Install once, then type `/raphael` in any Claude Code session, in any project | Inside your current Claude Code session, reuses its tools | Global: `~/.claude/raphael/facts.md` core + `archive/` (all projects share it) |
| **Standalone app** | `python -m raphael.main` from this repo | Its own dedicated SDK session, isolated tool permissions | Project-local: `memory/facts.md` (this repo only) |

Pick `/raphael` for everyday convenience across every project. Pick the
standalone app when you want Raphael fully isolated with its own permission
scope.

Activation is manual by design — Raphael does not auto-load on every Claude
Code session start (no SessionStart hook). Invoke it explicitly.

### `/raphael*` commands
| Command | Does |
|---|---|
| `/raphael` | Activate Raphael's persona for the rest of the conversation |
| `/raphael-status` | Quick "Report." — core memory size vs ~8KB cap, archive files, and this project's Ayanokoji task/blockers, no full persona takeover |
| `/raphael-off` | Drop the persona, resume normal Claude Code voice |
| `/raphael-research` | Deep-research playbook (web, X, Reddit, YouTube transcripts, GitHub) — load before multi-source research |

### Install (one time, works everywhere after)
```bash
# after cloning this repo (see Setup below), copy the commands into your
# global Claude Code config:
mkdir -p ~/.claude/commands
cp commands/raphael.md commands/raphael-status.md commands/raphael-off.md commands/raphael-research.md ~/.claude/commands/
```
Windows PowerShell:
```powershell
New-Item -ItemType Directory -Force ~/.claude/commands
Copy-Item commands/raphael.md, commands/raphael-status.md, commands/raphael-off.md, commands/raphael-research.md ~/.claude/commands/
```
Also install the bundled archify diagram skill globally, so `/raphael` can
draw diagrams in any project:
```bash
mkdir -p ~/.claude/skills
cp -r .claude/skills/archify ~/.claude/skills/
node ~/.claude/skills/archify/bin/archify.mjs doctor   # expect "Archify is ready."
```
Windows PowerShell:
```powershell
New-Item -ItemType Directory -Force ~/.claude/skills
Copy-Item -Recurse .claude/skills/archify ~/.claude/skills/
node ~/.claude/skills/archify/bin/archify.mjs doctor
```

Then, in any Claude Code session, in any project, type `/raphael` — no clone
needed per-project once this is installed.

### Optional: Gemini as a sub-agent (saves Claude credits)
Raphael can hand bulk reading/summarizing (long transcripts, logs, many files)
to Google Gemini through the Antigravity CLI (`agy`), using a Google AI Pro
quota instead of Claude's. Claude keeps decisions and edits; Gemini's output is
treated as a draft and spot-checked against the sources.

1. Install the Antigravity CLI per Google's instructions and put `agy` on PATH.
2. Log in once on each machine: `agy login` (in Claude Code: `! agy login`).
3. Install the skill and the sub-agent globally:
```bash
mkdir -p ~/.claude/skills ~/.claude/agents
cp -r .claude/skills/gemini-agy ~/.claude/skills/
cp agents/gemini-worker.md ~/.claude/agents/
agy usage   # shows the 5-hour / weekly quota left
```
Windows PowerShell:
```powershell
New-Item -ItemType Directory -Force ~/.claude/skills, ~/.claude/agents
Copy-Item -Recurse .claude/skills/gemini-agy ~/.claude/skills/
Copy-Item agents/gemini-worker.md ~/.claude/agents/
agy usage
```
Use it by saying "ให้ Gemini ..." / "use Gemini to summarize ...", or let
Raphael delegate bulk reads on its own.

### Setting up another machine (e.g. a work PC)
`git pull` here, then re-run the copy commands above (commands, archify,
gemini-agy, gemini-worker). Raphael's memory (`~/.claude/raphael/`) is
per-machine by design and is never synced through git, so the new machine
starts with an empty `facts.md` and keeps its own; on work machines it stores
only preferences and neutral project status, never employer data.

### Explaining work with diagrams (archify)

Thai text uses the bundled **Mali** font (SIL OFL 1.1). Updating archify wipes it, so
run `node tools/archify-thai-font/apply.mjs` again after every update (Node only, safe to
repeat; pass a folder to patch another copy). It also wraps Thai at words.
Ask Raphael to explain or visualize a project — e.g. `/raphael explain this
project's pipeline as a diagram` — and it writes a typed JSON spec from the
real files, validates it, and renders a standalone HTML diagram under
`<project>/.archify/<type>-<slug>-<timestamp>/`. Open the `.html` in any
browser or send it to whoever needs the explanation; the viewer has a theme
toggle and PNG/JPEG/SVG/WebP export.

Note: `finalize` uses hard links, so it fails when the project is on an
exFAT/FAT drive — Raphael builds in its scratchpad and copies the result back.


## Requirements
| Requirement | Version | Check with |
|---|---|---|
| Python | 3.12+ | `python --version` |
| Claude Code CLI | 2.x | `claude --version` |
| git | any recent | `git --version` |
| Node.js | 18+ (for archify diagrams) | `node --version` |
| Claude subscription | Pro or Max | login step below |

Python package (installed in step 3): `claude-agent-sdk`.

## Setup — from a fresh terminal

**1. Install prerequisites (skip any you already have)**

Windows (PowerShell):
```powershell
winget install Python.Python.3.12
winget install Git.Git
# Claude Code CLI:
irm https://claude.ai/install.ps1 | iex
```
macOS/Linux:
```bash
# Python 3.12+ and git via your package manager, then:
curl -fsSL https://claude.ai/install.sh | bash
```
Close and reopen the terminal after installing so PATH updates.

**2. Get the code**
```bash
git clone git@github.com:kimurasaika/Raphael.git
cd Raphael
```
(No SSH key? Use `git clone https://github.com/kimurasaika/Raphael.git`.)

**3. Install the Python dependency**
```bash
pip install -r requirements.txt
```

**4. Log in with your Claude subscription (one time)**
```bash
claude login
```
Browser opens — sign in with the account that has your Pro/Max plan.
Do NOT set `ANTHROPIC_API_KEY`; if it is set, unset it, or the SDK will
bill pay-per-use instead of using your subscription.

**5. Run Raphael**

Standalone app:
```bash
python -m raphael.main
```
Type your message at the `Master>` prompt. `exit` or `quit` to leave.

| In chat | Does |
|---|---|
| `/plan` | Toggle plan mode — read-only, Raphael plans but changes nothing |
| `/undo` | Restore files to how they were before your last message (chat history stays) |
| `/cost` | This session's message count and estimated cost |
| `/help` | List commands |

- `python -m raphael.main --continue` resumes the previous session.
- Every message's cost/usage is appended to `logs/usage.jsonl` (gitignored).
  Costs are estimates — billing still goes through your subscription.
- Optional cap: set `RAPHAEL_MAX_BUDGET_USD` to stop a single message that runs
  past that estimated cost. Each message is also capped at 50 agent turns.
- On exit, if `memory/facts.md` is over ~4,000 characters, the memory-curator
  compresses it.

Or, if you installed the slash command above, just type `/raphael` in any
Claude Code session.

**6. Verify (optional)**
```bash
python tests/smoke_test.py
```
Expect `SMOKE TEST PASS` and exit code 0.

Deeper checks (each one uses real messages from your subscription quota):
```bash
python tests/subagent_test.py   # verifier sub-agent gets called
python tests/features_test.py   # /undo, /plan, usage log
python tests/run_evals.py       # 8 cases in tests/evals/cases.json, LLM-judged
python tests/run_evals.py --case thai-reply   # one case
```
Eval results are appended to `logs/evals.jsonl`. Add cases to `cases.json` as you
find replies you didn't like — the suite is meant to grow from real use.

## Troubleshooting
- `claude: command not found` → reopen terminal, or re-run the installer in step 1.
- Auth errors from the SDK → run `claude login` again; make sure
  `ANTHROPIC_API_KEY` is not set in your environment.
- Garbled characters on Windows → run `chcp 65001` or use Windows Terminal.

## Memory
- Standalone app: `memory/facts.md` in this repo (gitignored, project-local).
- `/raphael` slash command: global, shared across every project on your
  machine, in two tiers (Letta-style core / archival):
  - `~/.claude/raphael/facts.md` — **core**: preferences, machine facts, one
    line per project. Loaded every session, capped at ~8KB.
  - `~/.claude/raphael/archive/<project>.md` — full details per project,
    no cap. Raphael reads the matching file only when the task touches it.

Tell Raphael "remember ..." in either mode to add facts. Data never leaves
your machine.

Whatever is loaded at session start is a recurring token cost, so it is kept
small: in `/raphael`, new details go to the archive and core is trimmed into
the archive once it passes ~8KB (never deleted). The standalone app keeps one
file and its memory-curator compresses it on exit past ~4,000 characters.

## Third-party
`.claude/skills/archify/` is [archify](https://github.com/tt-a1i/archify)
v3.4.0 by tt-a1i, Apache License 2.0, modified here by
`tools/archify-thai-font` (Thai font and word wrapping) (see its `LICENSE`, `NOTICE` and
`THIRD_PARTY_NOTICES.md`).
