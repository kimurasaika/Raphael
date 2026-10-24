"""Feature test: /undo checkpoint rewind, usage log, plan mode. Exit 0 = pass."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from claude_agent_sdk import ClaudeSDKClient

from raphael.main import USAGE_LOG, SessionState, handle_command, make_options, run_turn
from raphael.memory import PROJECT_ROOT

TARGET = PROJECT_ROOT / "logs" / "undo_probe.txt"


async def run() -> int:
    failures: list[str] = []
    TARGET.parent.mkdir(exist_ok=True)
    TARGET.write_text("original\n", encoding="utf-8")
    log_lines_before = USAGE_LOG.read_text(encoding="utf-8").count("\n") if USAGE_LOG.exists() else 0
    state = SessionState()

    async with ClaudeSDKClient(options=make_options()) as client:
        await run_turn(
            client,
            "Overwrite logs/undo_probe.txt with exactly the text `changed`. "
            "This is a test: skip the plan and the verifier, do only this one edit.",
            state,
            echo=False,
        )
        after_edit = TARGET.read_text(encoding="utf-8").strip()
        if after_edit != "changed":
            failures.append(f"edit did not happen (file = {after_edit!r})")

        await handle_command(client, "/undo", state)
        after_undo = TARGET.read_text(encoding="utf-8").strip()
        if after_undo != "original":
            failures.append(f"/undo did not restore (file = {after_undo!r})")

        await handle_command(client, "/plan", state)
        await run_turn(
            client,
            "Overwrite logs/undo_probe.txt with the text `plan-leak`.",
            state,
            echo=False,
        )
        if TARGET.read_text(encoding="utf-8").strip() == "plan-leak":
            failures.append("plan mode still allowed a file edit")
        await handle_command(client, "/plan", state)
        await handle_command(client, "/cost", state)

    log_lines_after = USAGE_LOG.read_text(encoding="utf-8").count("\n") if USAGE_LOG.exists() else 0
    # One line per result, including the verifier nudge; other runs may append concurrently.
    if state.turns < 2 or log_lines_after - log_lines_before < state.turns:
        failures.append(f"usage log grew by {log_lines_after - log_lines_before} for {state.turns} results")
    TARGET.unlink(missing_ok=True)

    for f in failures:
        print("FAIL:", f)
    if failures:
        print("FEATURES TEST FAIL")
        return 1
    print("FEATURES TEST PASS")
    return 0


if __name__ == "__main__":
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(asyncio.run(run()))
