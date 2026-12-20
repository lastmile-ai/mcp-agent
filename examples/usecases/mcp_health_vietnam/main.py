"""Example connecting mcp-agent to Health Vietnam's remote Streamable HTTP MCP server."""

import argparse
import asyncio
import json

from mcp_agent.agents.agent import Agent
from mcp_agent.app import MCPApp
from mcp_agent.workflows.llm.augmented_llm_openai import OpenAIAugmentedLLM

app = MCPApp(name="mcp_health_vietnam")


async def run_tools_only() -> None:
    """Verify live MCP connectivity and deterministic calculator execution without an LLM key."""
    async with app.run() as agent_app:
        logger = agent_app.logger
        agent = Agent(
            name="health-vietnam-tools",
            instruction="Call read-only Health Vietnam MCP tools.",
            server_names=["health_vietnam"],
        )
        async with agent:
            tools = await agent.list_tools()
            tool_names = [tool.name for tool in tools.tools]
            logger.info("Available tools", data=tool_names)

            bmi_result = await agent.call_tool(
                name="calculate_health_metric",
                arguments={
                    "tool": "bmi",
                    "inputs": {"weight_kg": 68, "height_cm": 172},
                    "lang": "en",
                },
            )
            print(json.dumps(bmi_result.model_dump(), indent=2, default=str))


async def run_agent(prompt: str) -> None:
    """Run an OpenAI-backed mcp-agent researcher using Health Vietnam tools."""
    async with app.run() as agent_app:
        logger = agent_app.logger
        agent = Agent(
            name="health-vietnam-researcher",
            instruction=(
                "Use Health Vietnam's read-only MCP tools to answer clinical metric "
                "and medical reference questions accurately with source citations."
            ),
            server_names=["health_vietnam"],
        )
        async with agent:
            llm = await agent.attach_llm(OpenAIAugmentedLLM)
            answer = await llm.generate_str(message=prompt)
            logger.info("Agent answer", data=answer)
            print(answer)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tools-only",
        action="store_true",
        help="List tools and call calculate_health_metric directly without an LLM key",
    )
    parser.add_argument(
        "prompt",
        nargs="?",
        default=(
            "Calculate the WHO Asia-Pacific BMI for 68 kg at 172 cm and recommend "
            "related clinical screening tools."
        ),
    )
    args = parser.parse_args()

    if args.tools_only:
        asyncio.run(run_tools_only())
    else:
        asyncio.run(run_agent(args.prompt))


if __name__ == "__main__":
    main()
