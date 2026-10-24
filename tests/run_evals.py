"""Eval runner: each case runs through Raphael, then an LLM judge scores it.

Usage: python tests/run_evals.py [--limit N] [--case ID]
Results are appended to logs/evals.jsonl. Exit 0 = every case passed.
"""

import argparse
import asyncio
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ClaudeSDKClient, TextBlock, query

from raphael.main import SessionState, make_options, run_turn
from raphael.memory import PROJECT_ROOT

CASES_FILE = Path(__file__).resolve().parent / "evals" / "cases.json"
RESULTS_LOG = PROJECT_ROOT / "logs" / "evals.jsonl"

JUDGE_PROMPT = """You are grading one reply from an AI assistant named Raphael.

Request: {prompt}
Expected behaviour: {expect}
Tools Raphael called (in order): {tools}
Raphael's reply:
<reply>
{reply}
</reply>

Raphael's intended style (do not penalise it): replies may start with "Answer." or "Report.", are deliberately terse, and need not say "Master" in every reply. When the expected behaviour states a fact, treat it as ground truth.

Score each criterion from 0.0 to 1.0:
- accuracy: facts and numbers are correct; nothing fabricated
- completeness: covers what the expected behaviour asks for
- tool_efficiency: right tools, no needless calls or sub-agents for simple asks
- persona: lean and calm, replies in the request's language
Then give pass = true only if the expected behaviour is met.

Respond with only one JSON object:
{{"accuracy": x, "completeness": x, "tool_efficiency": x, "persona": x, "pass": true|false, "reason": "one sentence"}}"""


async def run_case(case: dict) -> dict:
    # Goes through run_turn so the eval covers the chat loop's verifier enforcement too.
    state = SessionState()
    async with ClaudeSDKClient(options=make_options()) as client:
        reply = await run_turn(client, case["prompt"], state, echo=False)
    return {"reply": reply, "tools": state.last_tools, "cost_usd": round(state.cost_usd, 4)}


async def judge(case: dict, reply: str, tools: list[str]) -> dict:
    prompt = JUDGE_PROMPT.format(
        prompt=case["prompt"], expect=case["expect"], tools=", ".join(tools) or "(none)", reply=reply
    )
    text = ""
    options = ClaudeAgentOptions(tools=[], allowed_tools=[], model="sonnet", setting_sources=[], max_turns=1)
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    text += block.text
    match = re.search(r"\{.*\}", text, re.DOTALL)
    try:
        return json.loads(match.group(0)) if match else {"pass": False, "reason": "judge gave no JSON"}
    except json.JSONDecodeError:
        return {"pass": False, "reason": f"judge JSON unparsable: {text[:200]}"}


async def run(limit: int | None, case_id: str | None) -> int:
    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    if case_id:
        cases = [c for c in cases if c["id"] == case_id]
    if limit:
        cases = cases[:limit]
    RESULTS_LOG.parent.mkdir(exist_ok=True)

    passed = 0
    for case in cases:
        result = await run_case(case)
        score = await judge(case, result["reply"], result["tools"])
        passed += bool(score.get("pass"))
        mark = "PASS" if score.get("pass") else "FAIL"
        crit = " ".join(f"{k}={score.get(k)}" for k in ("accuracy", "completeness", "tool_efficiency", "persona"))
        print(f"[{mark}] {case['id']}: {crit}")
        print(f"       tools: {', '.join(result['tools']) or '(none)'}")
        print(f"       {score.get('reason', '')}")
        with RESULTS_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "case": case["id"],
                                **result, "score": score}, ensure_ascii=False) + "\n")

    print(f"\n{passed}/{len(cases)} passed")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    parser.add_argument("--case")
    args = parser.parse_args()
    sys.exit(asyncio.run(run(args.limit, args.case)))
