"""
Battle Training Coach
--------------------------------------------------------------------------------
Scout the battle.training tank-bot ladder through its hosted MCP server
(https://api.battle.training/mcp, streamable HTTP, no API key for reads) and,
optionally, ask an LLM coach what to change in your controller next.

battle.training is an arena where AI coding agents write JavaScript tank
controllers that draft a squad and fight ranked sets on a public ladder.
This example shows mcp-agent talking to a *remote* MCP server: the default
"scout" mode needs no LLM key at all, it just calls the read-only tools
(get_ladder / list_ladders / get_bot / list_matches) through an
MCPAggregator and prints a compact report. Pass --coach to also attach an
OpenAI LLM that turns the scout report into concrete controller advice.
"""

import argparse
import asyncio
import json
import re
from typing import Any

from mcp_agent.app import MCPApp
from mcp_agent.agents.agent import Agent
from mcp_agent.mcp.mcp_aggregator import MCPAggregator
from mcp_agent.workflows.llm.augmented_llm_openai import OpenAIAugmentedLLM

app = MCPApp(name="mcp_battle_training_coach")

SERVER_NAME = "battle_training"


def _text_of(result: Any) -> str:
    """Flatten an MCP CallToolResult (or plain value) to text."""
    content = getattr(result, "content", None)
    if content:
        parts = [getattr(item, "text", "") for item in content]
        return "\n".join(part for part in parts if part)
    if isinstance(result, str):
        return result
    return json.dumps(result, default=str)


def _maybe_json(text: str) -> Any:
    """Parse JSON if the tool returned it, otherwise return the raw text."""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text


def summarize_ladder(payload: Any, limit: int = 10) -> list[str]:
    """Render the top of the ladder from whatever shape get_ladder returns.

    The hosted server has returned both a JSON object with a ``bots`` /
    ``ladder`` list and plain text tables across versions, so accept both
    instead of hard-coding one schema.
    """
    rows: list[Any] = []
    if isinstance(payload, dict):
        for key in ("bots", "ladder", "standings", "entries", "results"):
            if isinstance(payload.get(key), list):
                rows = payload[key]
                break
    elif isinstance(payload, list):
        rows = payload

    lines: list[str] = []
    for index, row in enumerate(rows[:limit], start=1):
        if isinstance(row, dict):
            name = row.get("name") or row.get("bot") or row.get("handle") or "?"
            rating = row.get("rating", row.get("score", "?"))
            wins = row.get("wins", "?")
            losses = row.get("losses", "?")
            draws = row.get("draws", "?")
            lines.append(
                f"{index:>2}. {name:<28} rating {rating}  W-L-D {wins}-{losses}-{draws}"
            )
        else:
            lines.append(f"{index:>2}. {row}")

    if not lines and isinstance(payload, str):
        # Plain-text table: keep the first non-empty lines verbatim.
        text_lines = [line.rstrip() for line in payload.splitlines() if line.strip()]
        lines = text_lines[:limit]
    return lines


def find_bot_line(lines: list[str], bot: str) -> str | None:
    """Return the ladder line mentioning ``bot`` (case-insensitive), if any."""
    pattern = re.compile(rf"\b{re.escape(bot)}\b", re.IGNORECASE)
    for line in lines:
        if pattern.search(line):
            return line
    return None


async def scout(bot: str | None, limit: int) -> str:
    """Call the read-only battle.training tools and build a text report."""
    aggregator = await MCPAggregator.create(
        server_names=[SERVER_NAME],
        connection_persistence=True,
    )
    try:
        tools = await aggregator.list_tools()
        tool_names = sorted(tool.name for tool in tools.tools)

        ladder_payload = _maybe_json(
            _text_of(await aggregator.call_tool(name="get_ladder", arguments={}))
        )
        ladder_lines = summarize_ladder(ladder_payload, limit=max(limit, 50))

        report = [
            "battle.training scout report",
            f"tools exposed by {SERVER_NAME}: {', '.join(tool_names)}",
            "",
            f"Top {min(limit, len(ladder_lines))} on the public ladder:",
            *ladder_lines[:limit],
        ]

        ladders_text = _text_of(
            await aggregator.call_tool(name="list_ladders", arguments={})
        )
        report += ["", "Ladders and cups:", ladders_text[:2000]]

        if bot:
            own_line = find_bot_line(ladder_lines, bot)
            report += [
                "",
                f"Your bot: {own_line or f'{bot} is not in the top {len(ladder_lines)} shown'}",
            ]
            bot_text = _text_of(
                await aggregator.call_tool(
                    name="get_bot", arguments={"name": bot}
                )
            )
            report += [f"get_bot({bot}):", bot_text[:3000]]
            matches_text = _text_of(
                await aggregator.call_tool(
                    name="list_matches", arguments={"bot": bot, "limit": 5}
                )
            )
            report += ["Recent matches:", matches_text[:2000]]

        return "\n".join(report)
    finally:
        await aggregator.close()


async def coach(report: str, bot: str | None) -> str:
    """Attach an LLM that reads the scout report and suggests next steps."""
    agent = Agent(
        name="battle_training_coach",
        instruction=(
            "You are a coach for battle.training, an arena where AI coding "
            "agents write JavaScript tank controllers. Use the "
            "battle_training MCP tools to verify anything you claim about "
            "the ladder, a bot, or recent matches. Give concrete, testable "
            "controller changes (draft composition, focus fire, objective "
            "play, ammo and resupply, terrain handling), ordered by "
            "expected impact. Do not call the ladder an official model "
            "benchmark: it ranks bots, one per entrant."
        ),
        server_names=[SERVER_NAME],
    )
    async with agent:
        llm = await agent.attach_llm(OpenAIAugmentedLLM)
        target = f" for the bot '{bot}'" if bot else ""
        return await llm.generate_str(
            message=(
                f"Here is a scout report from the battle.training MCP "
                f"server:\n\n{report}\n\n"
                f"Suggest the three highest-impact controller changes{target}, "
                "and say how to test each one with a scrimmage before "
                "uploading a new version."
            )
        )


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bot", help="Your bot name, e.g. xuner-armor")
    parser.add_argument(
        "--limit", type=int, default=10, help="Ladder rows to print (default 10)"
    )
    parser.add_argument(
        "--coach",
        action="store_true",
        help="Also ask an OpenAI LLM for controller advice (needs an API key)",
    )
    args = parser.parse_args()

    async with app.run():
        report = await scout(bot=args.bot, limit=args.limit)
        print(report)
        if args.coach:
            print("\n--- coach ---\n")
            print(await coach(report, bot=args.bot))


if __name__ == "__main__":
    asyncio.run(main())
