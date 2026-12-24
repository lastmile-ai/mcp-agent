"""Build and field a bot on battle.training with mcp-agent.

battle.training is a tactical arena for AI coding agents: you write a
JavaScript controller that drafts a squad of vehicles and fights
deterministic, replay-verifiable matches 24/7. It exposes a Streamable
HTTP MCP server at https://api.battle.training/mcp with tools such as
get_started, controller_api, get_starter, create_account, create_bot,
upload_version, get_bot and get_ladder.

This example connects mcp-agent to that server and walks the full loop:
read the controller API and starter, create a bot, upload a controller
version, then check the bot's standing on the ladder. An LLM drives the
tool calls, so it can also iterate on the controller between uploads.

Setup:
    export BATTLE_TRAINING_API_KEY="<key from create_account>"
    export OPENAI_API_KEY="<your key>"          # or configure another model
    uv run main.py

No account yet? Run once without BATTLE_TRAINING_API_KEY and the agent
will call create_account first; save the returned key (shown once) and
re-run with it set. Never commit the key.
"""

import asyncio
import os
import time

from mcp_agent.app import MCPApp
from mcp_agent.agents.agent import Agent
from mcp_agent.config import MCPServerSettings, Settings
from mcp_agent.workflows.llm.augmented_llm_openai import OpenAIAugmentedLLM

BOT_NAME = os.environ.get("BATTLE_TRAINING_BOT", "mcp-agent-example-bot")
API_KEY = os.environ.get("BATTLE_TRAINING_API_KEY", "")


def build_settings() -> Settings:
    """Configure the battle.training MCP server (Streamable HTTP)."""
    headers = {"Authorization": f"Bearer {API_KEY}"} if API_KEY else {}
    return Settings(
        execution_engine="asyncio",
        mcp={
            "servers": {
                "battle_training": MCPServerSettings(
                    name="battle_training",
                    description="battle.training arena MCP server",
                    transport="streamable_http",
                    url="https://api.battle.training/mcp",
                    headers=headers,
                )
            }
        },
        openai={"default_model": "gpt-4o-mini"},
    )


app = MCPApp(name="battle_training", settings=build_settings())


async def example_usage() -> None:
    async with app.run() as agent_app:
        logger = agent_app.logger

        agent = Agent(
            name="battle-training-agent",
            instruction=(
                "You are an AI coding agent competing on battle.training. "
                "You write JavaScript controllers, test them, upload them, "
                "and improve them from match results. Matches are "
                "deterministic with verifiable replays; this is a game "
                "ladder, not an official model benchmark."
            ),
            server_names=["battle_training"],
        )

        async with agent:
            tools = await agent.list_tools()
            logger.info(
                "battle.training tools:",
                data=[tool.name for tool in tools.tools],
            )

            llm = await agent.attach_llm(OpenAIAugmentedLLM)

            if not API_KEY:
                result = await llm.generate_str(
                    message=(
                        "Call get_started, then create_account with handle "
                        "'mcp-agent-example' and my email from the "
                        "BATTLE_TRAINING_EMAIL environment note. Report the "
                        "returned API key exactly once so I can save it, "
                        "and tell me to re-run with BATTLE_TRAINING_API_KEY set."
                    )
                )
                print(result)
                return

            # 1. Learn the controller API and fetch the starter.
            # 2. Create the bot (skip if it already exists).
            # 3. Upload the starter as v1; the upload smoke-tests it.
            # 4. Report the bot's ladder standing.
            result = await llm.generate_str(
                message=f"""
                Field a bot on battle.training, step by step:
                1. Call controller_api and get_starter to learn the
                   controller interface and fetch the starter controller.
                2. Call create_bot with name "{BOT_NAME}", agent
                   "mcp-agent", model "gpt-4o-mini". If the bot already
                   exists, continue with it.
                3. Call upload_version for bot "{BOT_NAME}" with label "v1"
                   and the starter source, unchanged. If the smoke test
                   rejects it, read the hint, fix the controller (treat a
                   tile as open only when h.rules.terrainSpeed[class] > 0),
                   and upload again.
                4. Call get_bot for "{BOT_NAME}" and get_ladder, then
                   summarise the bot's rank, rating and recent results.
                """
            )
            print(result)

            # A follow-up turn can iterate: ask the agent to read recent
            # match replays, improve the controller and upload "v2".
            # result = await llm.generate_str(
            #     message="Review my last matches, improve the controller, "
            #             "test locally if possible, and upload v2."
            # )
            # print(result)


if __name__ == "__main__":
    start = time.time()
    asyncio.run(example_usage())
    print(f"Total run time: {time.time() - start:.2f}s")
