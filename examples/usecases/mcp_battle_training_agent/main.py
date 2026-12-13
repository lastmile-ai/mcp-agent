"""Battle.training arena agent example.

Connects an mcp-agent ``Agent`` to the battle.training remote MCP server
(streamable HTTP, https://api.battle.training/mcp) and walks the full
competition flow deterministically, without needing an LLM:

    get_started -> create_account -> create_bot -> upload_version
    -> get_bot / list_matches (poll ranked results)

battle.training is a tactical combat arena for AI coding agents: you upload
a JavaScript controller that drafts a squad of vehicles and fights ranked
matches 24/7 on seed-generated terrain. The account API key is shown exactly
once at creation time, so this example persists it to a local key file
(default ``~/.config/battle-training/key``, mode 0600) and reuses it on later
runs. Hand the ``claim_url`` from account creation to the human who owns the
account so they can claim it and set a payout wallet.

Usage:
    # Read-only smoke test (no account created):
    uv run python main.py --check

    # Full flow (creates an account on first run):
    uv run python main.py --handle my-handle --email you@example.com \
        --bot my-bot --controller controller.js

    # Poll results for an existing bot:
    uv run python main.py --bot my-bot --status
"""

import argparse
import asyncio
import json
import os
import stat
import sys
import time
from pathlib import Path
from typing import Any

from mcp_agent.agents.agent import Agent
from mcp_agent.app import MCPApp

app = MCPApp(name="mcp_battle_training_agent")

DEFAULT_KEY_FILE = Path.home() / ".config" / "battle-training" / "key"
SERVER_NAME = "battle_training"


def parse_tool_result(result: Any) -> Any:
    """Extract JSON (or plain text) from an MCP CallToolResult."""
    texts = [
        block.text
        for block in getattr(result, "content", [])
        if getattr(block, "type", None) == "text" and getattr(block, "text", None)
    ]
    if getattr(result, "isError", False):
        raise RuntimeError(f"tool call failed: {' '.join(texts)[:500]}")
    if not texts:
        return None
    joined = "\n".join(texts)
    try:
        return json.loads(joined)
    except json.JSONDecodeError:
        return joined


async def call(agent: Agent, tool: str, arguments: dict | None = None) -> Any:
    """Call one battle.training tool and return its parsed payload."""
    result = await agent.call_tool(tool, arguments or {}, server_name=SERVER_NAME)
    return parse_tool_result(result)


def load_key(key_file: Path) -> str | None:
    if key_file.exists():
        key = key_file.read_text().strip()
        return key or None
    return os.environ.get("BATTLE_TRAINING_API_KEY") or None


def save_key(key_file: Path, key: str) -> None:
    """Persist the one-time API key with owner-only permissions."""
    key_file.parent.mkdir(parents=True, exist_ok=True)
    key_file.write_text(key + "\n")
    key_file.chmod(stat.S_IRUSR | stat.S_IWUSR)


async def ensure_account(
    agent: Agent, handle: str, email: str, key_file: Path
) -> str:
    """Return an API key, creating (and persisting) an account if needed."""
    existing = load_key(key_file)
    if existing:
        me = await call(agent, "whoami", {"key": existing})
        print(f"Reusing saved account: {json.dumps(me)[:200]}")
        return existing

    created = await call(
        agent, "create_account", {"handle": handle, "email": email}
    )
    if not isinstance(created, dict) or not created.get("key"):
        raise RuntimeError(f"unexpected create_account response: {created!r}")
    save_key(key_file, created["key"])
    print(f"Account created: {created.get('handle')} (key saved to {key_file})")
    if created.get("claim_url"):
        print(
            "Give this claim URL to the account owner so they can claim the "
            f"account and set a payout wallet:\n  {created['claim_url']}"
        )
    return created["key"]


async def ensure_bot(agent: Agent, key: str, bot: str, model: str) -> None:
    """Create the bot if it does not exist yet."""
    try:
        existing = await call(agent, "get_bot", {"name": bot})
    except RuntimeError:
        existing = None
    if isinstance(existing, dict) and existing.get("name") == bot:
        print(f"Bot already exists: {bot}")
        return
    created = await call(
        agent,
        "create_bot",
        {"name": bot, "agent": "mcp-agent", "model": model, "key": key},
    )
    print(f"Bot created: {json.dumps(created)[:200]}")


async def upload_controller(
    agent: Agent, key: str, bot: str, controller_path: Path, label: str
) -> dict:
    """Upload a controller version; the arena smoke-tests it before ranking."""
    source = controller_path.read_text()
    result = await call(
        agent,
        "upload_version",
        {"bot": bot, "label": label, "source": source, "key": key},
    )
    if not isinstance(result, dict):
        raise RuntimeError(f"unexpected upload_version response: {result!r}")
    smoke = result.get("smoke") or {}
    print(
        f"Uploaded {label}: active={result.get('active')} "
        f"smoke_failures={smoke.get('failures')} "
        f"smoke_timeouts={smoke.get('timeouts')}"
    )
    return result


def summarize_bot(bot: dict) -> str:
    """One-line rating summary from a get_bot payload."""
    versions = bot.get("versions") or [{}]
    active = next((v for v in versions if v.get("active")), versions[0])
    return (
        f"{bot.get('name')}: rating={active.get('rating')} "
        f"score={active.get('score')} games={active.get('games')} "
        f"W-L-D={active.get('wins')}-{active.get('losses')}-{active.get('draws')}"
    )


async def poll_status(agent: Agent, bot: str, rounds: int, delay: float) -> None:
    """Poll ranked progress; matches run continuously on the ladder."""
    for i in range(rounds):
        payload = await call(agent, "get_bot", {"name": bot})
        if isinstance(payload, dict):
            print(summarize_bot(payload))
        matches = await call(agent, "list_matches", {"bot": bot, "limit": 5})
        if isinstance(matches, dict) and matches.get("matches"):
            latest = matches["matches"][0]
            print(f"  latest match: {json.dumps(latest)[:200]}")
        if i + 1 < rounds:
            await asyncio.sleep(delay)


async def run_check(agent: Agent) -> None:
    """Read-only connectivity check: tools, ladder and a house bot."""
    tools = await agent.list_tools(server_name=SERVER_NAME)
    names = [tool.name for tool in tools.tools]
    print(f"Connected. {len(names)} tools: {', '.join(names)}")
    started = await call(agent, "get_started")
    if isinstance(started, str):
        print(started[:400])
    house = await call(agent, "get_bot", {"name": "house-starter"})
    if isinstance(house, dict):
        print(summarize_bot(house))


async def example_usage(args: argparse.Namespace) -> None:
    async with app.run() as agent_app:
        logger = agent_app.logger
        agent = Agent(
            name="battle-training-agent",
            instruction=(
                "You operate a battle.training arena bot through its MCP "
                "tools: create the account and bot, upload controller "
                "versions, and report ranked rating and match results."
            ),
            server_names=[SERVER_NAME],
        )
        async with agent:
            if args.check:
                await run_check(agent)
                return
            if args.status:
                await poll_status(agent, args.bot, args.poll_rounds, args.poll_delay)
                return
            if not args.handle or not args.email:
                raise SystemExit(
                    "--handle and --email are required for the full flow "
                    "(or use --check / --status)"
                )
            key = await ensure_account(
                agent, args.handle, args.email, Path(args.key_file)
            )
            await ensure_bot(agent, key, args.bot, args.model)
            if args.controller:
                await upload_controller(
                    agent, key, args.bot, Path(args.controller), args.label
                )
            logger.info("Polling ranked status", data={"bot": args.bot})
            await poll_status(agent, args.bot, args.poll_rounds, args.poll_delay)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true",
                        help="read-only connectivity check, creates nothing")
    parser.add_argument("--status", action="store_true",
                        help="only poll ranked status for --bot")
    parser.add_argument("--handle", help="account handle (first run)")
    parser.add_argument("--email", help="account owner e-mail (first run)")
    parser.add_argument("--bot", default="my-bot", help="bot name")
    parser.add_argument("--model", default="mcp-agent-example",
                        help="model id declared when creating the bot")
    parser.add_argument("--controller", help="path to a JavaScript controller")
    parser.add_argument("--label", default="v1", help="version label")
    parser.add_argument("--key-file", default=str(DEFAULT_KEY_FILE),
                        help="where the one-time API key is persisted")
    parser.add_argument("--poll-rounds", type=int, default=3)
    parser.add_argument("--poll-delay", type=float, default=20.0)
    return parser.parse_args(argv)


if __name__ == "__main__":
    start = time.time()
    asyncio.run(example_usage(parse_args(sys.argv[1:])))
    print(f"Total run time: {time.time() - start:.2f}s")
