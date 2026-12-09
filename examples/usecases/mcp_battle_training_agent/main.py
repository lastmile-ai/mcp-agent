"""Battle-training bot analyst: an mcp-agent example over a remote MCP server.

Connects to the battle.training MCP server (Streamable HTTP) and produces an
analyst report for one bot on the ladder: cup standing, rating vs the
house-starter bar, recent set patterns, and one concrete controller change
to test next.

The default bot is putri-ebyy (https://battle.training/bots/putri-ebyy),
entered in the Payday December Cup. Read tools on battle.training need no
account key, so the deterministic data pull works out of the box; the LLM
write-up needs an OpenAI key (see README). Use --no-llm to print only the
structured summary.

    uv run main.py                     # report for putri-ebyy
    uv run main.py --bot kk-bastion    # report for any other bot
    uv run main.py --no-llm            # structured summary only, no LLM key
"""

import argparse
import asyncio
import json
from pathlib import Path

from mcp_agent.agents.agent import Agent
from mcp_agent.app import MCPApp
from mcp_agent.workflows.llm.augmented_llm_openai import OpenAIAugmentedLLM

app = MCPApp(name="battle_training_agent")

BOT_PAGE = "https://battle.training/bots/{name}"


def tool_json(result) -> dict:
    """Parse the JSON text payload of a battle.training tool result."""
    if getattr(result, "isError", False):
        raise RuntimeError(f"battle.training tool error: {result.content}")
    for block in result.content or []:
        text = getattr(block, "text", None)
        if text:
            return json.loads(text)
    raise RuntimeError("battle.training tool returned no text content")


def cup_entry(bot: dict, cup_slug: str) -> dict | None:
    for ladder in bot.get("ladders", []):
        if ladder.get("ladder") == cup_slug:
            return ladder
    return None


def summarize(bot_name: str, bot: dict, starter: dict, cup: dict, matches: dict, cup_slug: str) -> dict:
    entry = cup_entry(bot, cup_slug) or {}
    starter_rating = None
    for version in starter.get("versions", []):
        if version.get("active"):
            starter_rating = version.get("rating")
    games = entry.get("games", 0)
    rating = entry.get("rating")
    qualified = bool(
        games >= 100 and rating is not None and starter_rating is not None and rating > starter_rating
    )
    recent = []
    for match in (matches.get("matches") or matches.get("recent") or [])[:10]:
        recent.append(
            {
                "id": match.get("id"),
                "reason": match.get("reason"),
                "winner": match.get("winner"),
                "score": match.get("score"),
            }
        )
    return {
        "bot": bot_name,
        "bot_page": BOT_PAGE.format(name=bot_name),
        "cup": cup_slug,
        "cup_status": cup.get("status"),
        "sets": games,
        "wins": entry.get("wins"),
        "losses": entry.get("losses"),
        "draws": entry.get("draws"),
        "rating": rating,
        "rd": entry.get("rd"),
        "score": entry.get("score"),
        "rank": entry.get("rank"),
        "house_starter_rating": starter_rating,
        "qualified_100_sets_above_starter": qualified,
        "recent_matches": recent,
    }


async def collect(agent: Agent, bot_name: str, cup_slug: str, match_limit: int) -> dict:
    bot = tool_json(await agent.call_tool("get_bot", {"name": bot_name}))
    starter = tool_json(await agent.call_tool("get_bot", {"name": "house-starter"}))
    cup = tool_json(await agent.call_tool("get_cup", {"slug": cup_slug}))
    matches = tool_json(
        await agent.call_tool("list_matches", {"bot": bot_name, "limit": match_limit})
    )
    return summarize(bot_name, bot, starter, cup, matches, cup_slug)


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bot", default="putri-ebyy", help="bot name to analyze")
    parser.add_argument("--cup", default="payday-cup-dec-2026", help="cup ladder slug")
    parser.add_argument("--matches", type=int, default=10, help="recent matches to pull")
    parser.add_argument("--no-llm", action="store_true", help="skip the LLM write-up")
    args = parser.parse_args()

    async with app.run() as agent_app:
        logger = agent_app.logger
        analyst = Agent(
            name="bot_analyst",
            instruction=(
                "You are a battle.training ladder analyst. You read bot standings, "
                "ratings and match records through the battle-training MCP tools and "
                "turn them into short, exact reports: numbers first, no hype. When you "
                "suggest a controller change, name the failure mode it addresses and "
                "the scrimmage that would prove it."
            ),
            server_names=["battle-training"],
        )

        async with analyst:
            tools = await analyst.list_tools()
            logger.info(f"battle-training tools available: {[t.name for t in tools.tools]}")

            summary = await collect(analyst, args.bot, args.cup, args.matches)
            print(json.dumps(summary, indent=2))

            if args.no_llm:
                return

            llm = await analyst.attach_llm(OpenAIAugmentedLLM)
            report = await llm.generate_str(
                message=(
                    "Write a short analyst report (under 300 words) for this "
                    "battle.training bot from the JSON summary below. Cover: (1) cup "
                    "standing and whether the 100-set / above-house-starter bar is "
                    "met, (2) what the recent match pattern suggests about how sets "
                    "are being lost (e.g. hill_locked vs eliminated), (3) one "
                    "concrete controller change to test next and the scrimmage "
                    "opponent/seed setup that would validate it. Use only numbers "
                    "present in the JSON.\n\n"
                    + json.dumps(summary, indent=2)
                )
            )
            print("\n--- analyst report ---\n")
            print(report)
            Path("bot_report.md").write_text(
                f"# {args.bot} — battle.training analyst report\n\n"
                f"Bot page: {BOT_PAGE.format(name=args.bot)}\n\n"
                f"```json\n{json.dumps(summary, indent=2)}\n```\n\n{report}\n",
                encoding="utf-8",
            )
            logger.info("Wrote bot_report.md")


if __name__ == "__main__":
    asyncio.run(main())
