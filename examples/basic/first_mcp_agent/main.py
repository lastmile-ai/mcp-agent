"""Your first MCP agent: fetch a web page and summarize it.

Companion to the tutorial at docs/tutorials/your-first-mcp-agent.mdx.
Tested with mcp-agent==0.2.6, mcp 1.30.0, openai 3.77.0 / anthropic 1.17.0,
Python 3.12 (see requirements.txt for the pins that matter).

For the Anthropic variant, see the provider configuration and Python changes in the
tutorial (import AnthropicAugmentedLLM and pass it to attach_llm).
"""

import asyncio

from mcp_agent.app import MCPApp
from mcp_agent.agents.agent import Agent
from mcp_agent.workflows.llm.augmented_llm_openai import OpenAIAugmentedLLM

app = MCPApp(name="first_mcp_agent")


async def example_usage() -> str:
    """Fetch https://modelcontextprotocol.io and summarize it in one sentence."""
    async with app.run() as agent_app:
        logger = agent_app.logger

        # The agent's tools come from the MCP servers declared in
        # mcp_agent.config.yaml. "fetch" gives it one tool: fetch a URL.
        agent = Agent(
            name="fetcher",
            instruction="""You can fetch web pages.
                Return the requested information when asked.""",
            server_names=["fetch"],
        )

        async with agent:
            logger.info("Connected to MCP servers")

            # Attach an LLM to the agent. The model and API key come from
            # mcp_agent.config.yaml and mcp_agent.secrets.yaml.
            llm = await agent.attach_llm(OpenAIAugmentedLLM)

            # One prompt in, one answer out. The agent decides on its own
            # when (and with which arguments) to call the fetch tool.
            result = await llm.generate_str(
                "Fetch https://modelcontextprotocol.io and summarize "
                "what the Model Context Protocol is in one sentence."
            )
            logger.info("Agent response", data={"result": result})
            return result


if __name__ == "__main__":
    asyncio.run(example_usage())
