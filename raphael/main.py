"""Raphael CLI — persistent multi-turn chat session on Claude subscription auth."""

import asyncio
import json
import os
import sys
import time
from dataclasses import dataclass, field

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    HookMatcher,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
    UserMessage,
)

from raphael.agents import AGENTS
from raphael.memory import FACTS_FILE, PROJECT_ROOT, ensure_memory_file, load_facts
from raphael.persona import build_system_prompt

# "Agent" is the sub-agent tool; "Task" is its older name, kept for older CLIs.
ALLOWED_TOOLS = [
    "Bash", "Read", "Write", "Edit", "Glob", "Grep", "WebSearch", "WebFetch", "Skill",
    "TodoWrite", "Agent", "Task",
]

USAGE_LOG = PROJECT_ROOT / "logs" / "usage.jsonl"
MAX_TURNS = 50
# facts.md is re-read into every session; past this size the curator compresses it on exit.
MEMORY_CURATE_CHARS = 4000
EDIT_TOOLS = {"Write", "Edit", "NotebookEdit"}
VERIFY_NUDGE = (
    "You changed files but did not call the verifier. Delegate a check to the "
    "`verifier` sub-agent now with my original request and what you changed, wait "
    "for its verdict, fix anything on FAIL, then give me the final report."
)

HELP = """Commands:
  /plan   toggle plan mode (read-only: Raphael plans, changes nothing)
  /undo   restore files to how they were before the last message
  /cost   show this session's usage
  /help   show this list
  exit    end the session"""


@dataclass
class SessionState:
    plan_mode: bool = False
    # uuid of Master's message for each turn, oldest first — rewind targets for /undo.
    checkpoints: list[str] = field(default_factory=list)
    turns: int = 0
    cost_usd: float = 0.0
    # Raphael's own tool calls during the current message (sub-agents excluded).
    last_tools: list[str] = field(default_factory=list)


async def keep_subagents_in_foreground(input_data: dict, tool_use_id: str | None, context: object) -> dict:
    """Without an explicit False the CLI backgrounds sub-agents, and Raphael reported before the verdict."""
    tool_input = input_data.get("tool_input", {})
    if tool_input.get("run_in_background") is False:
        return {}
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "updatedInput": {**tool_input, "run_in_background": False},
        }
    }


def make_options(continue_session: bool = False) -> ClaudeAgentOptions:
    budget = os.environ.get("RAPHAEL_MAX_BUDGET_USD")
    return ClaudeAgentOptions(
        system_prompt=build_system_prompt(load_facts()),
        # `tools` limits what exists at all; `allowed_tools` auto-approves them.
        tools=ALLOWED_TOOLS,
        allowed_tools=ALLOWED_TOOLS,
        agents=AGENTS,
        hooks={"PreToolUse": [HookMatcher(matcher="Agent|Task", hooks=[keep_subagents_in_foreground])]},
        permission_mode="acceptEdits",
        cwd=str(PROJECT_ROOT),
        setting_sources=["project"],
        continue_conversation=continue_session,
        enable_file_checkpointing=True,
        # Needed so the stream returns Master's messages with a uuid to rewind to.
        extra_args={"replay-user-messages": None},
        max_turns=MAX_TURNS,
        max_budget_usd=float(budget) if budget else None,
    )


def log_usage(result: ResultMessage) -> None:
    USAGE_LOG.parent.mkdir(exist_ok=True)
    entry = {
        "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "session_id": result.session_id,
        "cost_usd": result.total_cost_usd,
        "num_turns": result.num_turns,
        "duration_ms": result.duration_ms,
        "is_error": result.is_error,
        "subtype": result.subtype,
        "usage": result.usage,
    }
    with USAGE_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def tool_label(block: ToolUseBlock) -> str:
    if block.name in ("Agent", "Task"):
        return f"{block.name}({block.input.get('subagent_type', '?')})"
    return block.name


async def stream_reply(
    client: ClaudeSDKClient, prompt: str, state: SessionState, echo: bool, take_checkpoint: bool
) -> str:
    """Send one message, stream Raphael's own text, record checkpoint, tools and usage."""
    await client.query(prompt)
    reply = ""
    async for message in client.receive_response():
        # Sub-agent messages carry a parent_tool_use_id; track and show only Raphael's own.
        if isinstance(message, UserMessage):
            if take_checkpoint and message.uuid and message.parent_tool_use_id is None:
                state.checkpoints.append(message.uuid)
                take_checkpoint = False
        elif isinstance(message, AssistantMessage) and message.parent_tool_use_id is None:
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    state.last_tools.append(tool_label(block))
                elif isinstance(block, TextBlock):
                    reply += block.text
                    if echo:
                        print(block.text, end="", flush=True)
        elif isinstance(message, ResultMessage):
            state.turns += 1
            state.cost_usd += message.total_cost_usd or 0.0
            log_usage(message)
            if message.is_error and echo:
                print(f"\n[stopped: {message.subtype}]", end="")
    return reply


async def run_turn(
    client: ClaudeSDKClient, prompt: str, state: SessionState, echo: bool = True
) -> str:
    """One message from Master. If Raphael changed files without the verifier, make it verify."""
    state.last_tools = []
    reply = await stream_reply(client, prompt, state, echo, take_checkpoint=True)
    # The persona rule alone was skipped in evals, so the loop enforces it (once per message).
    edited = any(t in EDIT_TOOLS for t in state.last_tools)
    verified = any(t.endswith("(verifier)") for t in state.last_tools)
    if edited and not verified and not state.plan_mode:
        if echo:
            print("\n[verifying...]\n", end="", flush=True)
        reply += "\n" + await stream_reply(client, VERIFY_NUDGE, state, echo, take_checkpoint=False)
    return reply


async def handle_command(client: ClaudeSDKClient, command: str, state: SessionState) -> None:
    if command == "/plan":
        state.plan_mode = not state.plan_mode
        await client.set_permission_mode("plan" if state.plan_mode else "acceptEdits")
        print(f"Plan mode {'ON — read-only' if state.plan_mode else 'OFF'}.\n")
    elif command == "/undo":
        if not state.checkpoints:
            print("Nothing to undo.\n")
            return
        await client.rewind_files(state.checkpoints.pop())
        print("Files restored to before the last message. (The conversation itself is unchanged.)\n")
    elif command == "/cost":
        print(f"{state.turns} messages, ~${state.cost_usd:.4f} (estimate; billed via subscription). "
              f"Log: {USAGE_LOG}\n")
    else:
        print(HELP + "\n")


async def curate_memory_if_large(client: ClaudeSDKClient, state: SessionState) -> None:
    if not FACTS_FILE.exists() or len(FACTS_FILE.read_text(encoding="utf-8")) <= MEMORY_CURATE_CHARS:
        return
    print("Compressing memory before shutdown...")
    await run_turn(
        client,
        "Delegate to the memory-curator sub-agent: compress memory/facts.md. "
        "Reply with only its before/after size.",
        state,
    )
    print()


async def chat(continue_session: bool = False) -> None:
    ensure_memory_file()
    state = SessionState()
    resumed = " Resuming the previous session." if continue_session else ""
    print(f"Raphael online.{resumed} Type /help for commands, 'exit' to end.\n")
    async with ClaudeSDKClient(options=make_options(continue_session)) as client:
        while True:
            try:
                user_input = input("Master> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit"):
                break
            if user_input.startswith("/"):
                await handle_command(client, user_input.split()[0].lower(), state)
                continue

            print("Raphael> ", end="", flush=True)
            await run_turn(client, user_input, state)
            print("\n")

        await curate_memory_if_large(client, state)

    print("Raphael signing off. Farewell, Master.")


def main() -> None:
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(chat(continue_session="--continue" in sys.argv[1:]))


if __name__ == "__main__":
    main()
