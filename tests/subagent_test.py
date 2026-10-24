"""Sub-agent test: Raphael delegates a check to the verifier. Exit 0 = pass."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from claude_agent_sdk import AssistantMessage, TextBlock, ToolUseBlock, query

from raphael.main import make_options

PROMPT = (
    "Count the non-empty lines in raphael/agents.py and tell me the number. "
    "Follow your planning and verification protocol."
)


async def run() -> int:
    tools_used: list[str] = []
    verifier_called = False
    reply = ""
    async for message in query(prompt=PROMPT, options=make_options()):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    tools_used.append(block.name)
                    if block.name in ("Agent", "Task") and block.input.get("subagent_type") == "verifier":
                        verifier_called = True
                elif isinstance(block, TextBlock):
                    reply += block.text

    print("--- tools used ---")
    print(", ".join(tools_used) or "(none)")
    print("--- reply ---")
    print(reply)
    print("-------------")
    if verifier_called:
        print("SUBAGENT TEST PASS")
        return 0
    print("SUBAGENT TEST FAIL: verifier sub-agent was never called")
    return 1


if __name__ == "__main__":
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(asyncio.run(run()))
