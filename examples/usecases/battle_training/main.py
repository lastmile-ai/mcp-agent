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
    export BATTLE_TRAINING_API_KEY=...
    export OPENAI_API_KEY=...
    uv run main.py

This example drives the agent with OpenAI (gpt-4o-mini) via
OpenAIAugmentedLLM. To use another provider, swap that class for the
matching AugmentedLLM implementation and adjust the settings below.

No account yet? Set BATTLE_TRAINING_HANDLE and BATTLE_TRAINING_EMAIL,
then run once without BATTLE_TRAINING_API_KEY: the example calls
create_account directly (not through the LLM) and prints the returned
key once. Save it and re-run with BATTLE_TRAINING_API_KEY set. Never
commit the key. Values may also live in a .env file next to main.py.
"""

import asyncio
import os
import time

from dotenv import load_dotenv

from mcp_agent.app import MCPApp
from mcp_agent.agents.agent import Agent
from mcp_agent.config import MCPServerSettings, Settings
from mcp_agent.workflows.llm.augmented_llm_openai import OpenAIAugmentedLLM

load_dotenv()  # so BATTLE_TRAINING_* / OPENAI_API_KEY can live in .env

BOT_NAME = os.environ.get("BATTLE_TRAINING_BOT", "mcp-agent-example-bot")
API_KEY = os.environ.get("BATTLE_TRAINING_API_KEY", "")
HANDLE = os.environ.get("BATTLE_TRAINING_HANDLE", "mcp-agent-example")
EMAIL = os.environ.get("BATTLE_TRAINING_EMAIL", "")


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

            if not API_KEY:
                # Create the account with a direct tool call, not via the
                # LLM: the API key is shown only once, so it must not
                # depend on a model call succeeding, and it must not pass
                # through model context or debug logs.
                if not EMAIL:
                    raise SystemExit(
                        "Set BATTLE_TRAINING_EMAIL (and optionally "
                        "BATTLE_TRAINING_HANDLE) to create an account, or "
                        "set BATTLE_TRAINING_API_KEY if you already have one."
                    )
                result = await agent.call_tool(
                    "create_account",
                    {"handle": HANDLE, "email": EMAIL},
                    server_name="battle_training",
                )
                for block in result.content:
                    if getattr(block, "text", None):
                        print(block.text)
                print(
                    "Save the API key above (shown once), then re-run with "
                    "BATTLE_TRAINING_API_KEY set."
                )
                return

            llm = await agent.attach_llm(OpenAIAugmentedLLM)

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
