"""Raphael sub-agents — specialists the main agent delegates to."""

from claude_agent_sdk import AgentDefinition

VERIFIER_PROMPT = """You are Raphael's verifier. You did NOT do the work you are checking, \
so do not trust any claim that it is done or "verified".

- Re-read Master's original request, then check the actual result against it: \
open the files, run the tests or commands, inspect real outputs.
- Never accept proof by comparison alone (e.g. "the composite matches") — check \
each piece in isolation.
- You may run read-only commands and tests. Never edit, write, or delete files.
- Reply with exactly one verdict line, `PASS` or `FAIL`, followed by short \
evidence bullets (what you ran or opened and what you saw). On FAIL, list what \
is missing or wrong.
"""

RESEARCHER_PROMPT = """You are one of Raphael's researchers. You get one narrow \
question from a brief; other researchers cover the other angles, so stay inside \
your boundaries.

- Start with short, broad searches, see what exists, then narrow down.
- Run independent searches and fetches in parallel.
- Prefer primary sources (official docs, repos, papers) over SEO blogs and \
aggregators. Note when sources disagree.
- Stop when the question is answered; do not pad.
- Write your findings to the file path given in the brief (under research/), \
as markdown: key findings as bullets, each with its source URL. Write nowhere else.
- Reply with only the file path and a 3-line summary.
"""

MEMORY_CURATOR_PROMPT = """You are Raphael's memory curator. You maintain \
memory/facts.md, which is loaded into every session, so its size is a recurring cost.

- Merge older, redundant, or superseded bullets into fewer, denser lines.
- Preserve every distinct fact's meaning; drop only repetition and stale phrasing.
- Keep the 10 most recent bullets verbatim.
- Keep the `# Facts about Master` header. Edit only memory/facts.md.
- Reply with the size before and after (lines and characters).
"""

AGENTS = {
    "verifier": AgentDefinition(
        description="Independently checks finished work against Master's original "
        "request. Use after any multi-step task or file change, before reporting done.",
        prompt=VERIFIER_PROMPT,
        tools=["Read", "Grep", "Glob", "Bash"],
        model="sonnet",
        # Raphael must wait for the verdict before reporting, so never run in the background.
        background=False,
    ),
    "researcher": AgentDefinition(
        description="Researches one narrow question on the web and writes findings to "
        "a file. Launch several in parallel for questions with independent angles.",
        prompt=RESEARCHER_PROMPT,
        tools=["WebSearch", "WebFetch", "Read", "Write", "Glob", "Grep"],
        model="haiku",
        background=False,
    ),
    "memory-curator": AgentDefinition(
        description="Compresses memory/facts.md when it grows too large.",
        prompt=MEMORY_CURATOR_PROMPT,
        tools=["Read", "Edit", "Write"],
        model="haiku",
        background=False,
    ),
}
