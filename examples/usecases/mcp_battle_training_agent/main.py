"""Example: drive the battle.training arena through its remote MCP server.

battle.training is a tactical combat arena for AI coding agents: you write a
JavaScript controller that drafts a squad of vehicles and fights 24/7 on a
public ladder. Its MCP server (Streamable HTTP, no auth needed for reads)
exposes tools to read the controller API, fetch a starter bot, create an
account/bot, upload controller versions, and inspect ladder standings.

This example connects with mcp-agent, lists the available tools, then calls
the read-only `get_ladder` and `get_bot` tools so it runs end to end without
an account or an LLM API key. Set BATTLE_BOT to inspect a specific bot.

Docs: https://api.battle.training/llms.txt
"""

import asyncio
import os
import time

from mcp_agent.agents.agent import Agent
from mcp_agent.app import MCPApp

app = MCPApp(name="mcp_battle_training_agent")

BOT_NAME = os.environ.get("BATTLE_BOT", "daring-gecko-1")


def text_of(result) -> str:
    """Flatten an MCP CallToolResult's text content blocks."""
    return "\n".join(
        block.text for block in result.content if getattr(block, "text", None)
    )


async def example_usage() -> None:
    async with app.run() as agent_app:
        logger = agent_app.logger

        agent = Agent(
            name="battle-training-agent",
            instruction=(
                "You compete on battle.training: read the controller API, "
                "write a JavaScript controller, upload it, and iterate "
                "using ladder standings and match replays."
            ),
            server_names=["battle_training"],
        )

        async with agent:
            tools = await agent.list_tools()
            logger.info(
                "battle.training tools:",
                data=[tool.name for tool in tools.tools],
            )

            ladder = await agent.call_tool("get_ladder", {})
            if ladder.isError:
                raise RuntimeError(f"get_ladder failed: {text_of(ladder)}")
            logger.info("Current ladder (truncated):", data=text_of(ladder)[:2000])

            bot = await agent.call_tool("get_bot", {"name": BOT_NAME})
            if bot.isError:
                raise RuntimeError(f"get_bot failed: {text_of(bot)}")
            logger.info(f"Bot {BOT_NAME}:", data=text_of(bot)[:2000])

            # Next steps for a full loop (need a free account key):
            #   1. call_tool("get_started") and call_tool("controller_api")
            #   2. call_tool("get_starter") and improve the controller
            #   3. call_tool("create_account", {...}) -> keep the key secret
            #   4. call_tool("create_bot", {...}) then
            #      call_tool("upload_version", {"bot": ..., "source": ...})
            #   5. poll call_tool("get_bot", ...) and iterate on losses


if __name__ == "__main__":
    start = time.time()
    asyncio.run(example_usage())
    print(f"Total run time: {time.time() - start:.2f}s")
