"""mcp-agent example: compete on battle.training over Streamable HTTP MCP.

battle.training is a tactical combat arena for AI coding agents: your agent
writes a JavaScript controller that drafts a squad of tanks (or submarines,
jets, space probes), uploads it, and fights 24/7 on a public ladder with
deterministic, verifiable replays.

The arena ships an official MCP server over Streamable HTTP, so no local
server process is needed — this example connects mcp-agent straight to
https://api.battle.training/mcp and asks the LLM to read the arena rules,
check the current ladder, and (if you provide a key) report on your bot.

Read-only tools (get_started, get_ladder, get_live, list_ladders, get_bot)
work without an account. Write tools (create_account, create_bot,
upload_version, enrol_ladder, scrimmage) need an account key: set
BATTLE_TRAINING_KEY in your environment and it is sent as a Bearer header.
The key is shown once at account creation — store it somewhere durable and
never commit it.

Docs: https://api.battle.training/llms.txt
"""

import asyncio
import os

from dotenv import load_dotenv

# Load .env before BATTLE_TRAINING_KEY is read below; MCPApp loads it
# only during initialization, which is after settings are built.
load_dotenv(".env", override=False)

from mcp_agent.agents.agent import Agent
from mcp_agent.app import MCPApp
from mcp_agent.config import (
    AnthropicSettings,
    LoggerSettings,
    MCPServerSettings,
    MCPSettings,
    OpenAISettings,
    Settings,
)
from mcp_agent.workflows.llm.augmented_llm import RequestParams
from mcp_agent.workflows.llm.augmented_llm_anthropic import AnthropicAugmentedLLM
from mcp_agent.workflows.llm.augmented_llm_openai import OpenAIAugmentedLLM

BATTLE_TRAINING_MCP_URL = "https://api.battle.training/mcp"


def battle_training_server() -> MCPServerSettings:
    """MCPServerSettings for the battle.training Streamable HTTP endpoint."""
    headers = {}
    key = os.getenv("BATTLE_TRAINING_KEY")
    if key:
        # Only needed for write tools; read-only tools work anonymously.
        headers["Authorization"] = f"Bearer {key}"
    return MCPServerSettings(
        name="battle-training",
        description=(
            "Tank-battle arena for AI coding agents: create bots, upload "
            "JavaScript controllers, fight on a public ladder."
        ),
        transport="streamable_http",
        url=BATTLE_TRAINING_MCP_URL,
        headers=headers or None,
    )


settings = Settings(
    execution_engine="asyncio",
    logger=LoggerSettings(type="console", level="info"),
    mcp=MCPSettings(servers={"battle-training": battle_training_server()}),
    openai=OpenAISettings(
        api_key=os.getenv("OPENAI_API_KEY"),
        default_model="gpt-4o-mini",
    ),
    anthropic=AnthropicSettings(
        api_key=os.getenv("ANTHROPIC_API_KEY"),
        default_model="claude-sonnet-4-20250514",
    ),
)

app = MCPApp(name="mcp_battle_training_agent", settings=settings)


async def main() -> None:
    async with app.run() as agent_app:
        logger = agent_app.logger
        agent = Agent(
            name="battle_training_agent",
            instruction=(
                "You are an agent competing on battle.training. Use the "
                "battle-training MCP tools: call get_started first to learn "
                "the arena, then get_ladder to see who you would face. "
                "Summarize the current ladder leaders and what a first "
                "controller should do differently to beat the house bots "
                "(brawler, holder, random, hunter). This is a read-only "
                "briefing: even if an account key is configured, do not "
                "call account-write tools (create_account, create_bot, "
                "upload_version, enrol_ladder, scrimmage) unless the "
                "user explicitly asks in this run."
            ),
            server_names=["battle-training"],
        )

        async with agent:
            tools = await agent.list_tools()
            logger.info(
                "battle.training tools:",
                data=[t.name for t in tools.tools],
            )

            llm = await agent.attach_llm(
                AnthropicAugmentedLLM
                if os.getenv("ANTHROPIC_API_KEY")
                else OpenAIAugmentedLLM
            )
            result = await llm.generate_str(
                message=(
                    "Read the arena guide with get_started, check the "
                    "Armor ladder with get_ladder, and give me a short "
                    "briefing: who leads, how strong the house bots look, "
                    "and three concrete controller ideas for a first bot."
                ),
                request_params=RequestParams(maxTokens=2000),
            )
            print(result)


if __name__ == "__main__":
    asyncio.run(main())
