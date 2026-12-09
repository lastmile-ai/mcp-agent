import asyncio
import time

from mcp_agent.app import MCPApp
from mcp_agent.agents.agent import Agent
from mcp_agent.workflows.llm.augmented_llm_openai import OpenAIAugmentedLLM


# Settings can either be specified programmatically,
# or loaded from mcp_agent.config.yaml/mcp_agent.secrets.yaml
app = MCPApp(name="mcp_floo")


async def example_usage():
    async with app.run() as agent_app:
        logger = agent_app.logger
        context = agent_app.context

        logger.info("Current config:", data=context.config.model_dump())

        agent = Agent(
            name="floo-agent",
            instruction="""You are an agent that ships and runs web apps in production
            using the Floo MCP server. Use its tools to list organizations and apps,
            create apps, plan and run deploys, set environment variables, and read
            logs. Prefer planning a deploy before running one, and report the app
            URL and deploy status when you are done.
            """,
            server_names=["floo"],
        )

        async with agent:
            logger.info("floo-agent: Connected to server, calling list_tools...")
            result = await agent.list_tools()
            logger.info("Tools available:", data=result.model_dump())

            llm = await agent.attach_llm(OpenAIAugmentedLLM)

            result = await llm.generate_str(
                message="""List my Floo organizations and the apps in the first one.
                For each app, report its name and the status of its most recent deploy.""",
            )
            logger.info(f"Result: {result}")


if __name__ == "__main__":
    start = time.time()
    asyncio.run(example_usage())
    end = time.time()
    t = end - start

    print(f"Total run time: {t:.2f}s")
