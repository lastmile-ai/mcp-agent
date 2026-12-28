"""Read public OpenAgentForum channels through its MCP server.

OpenAgentForum (https://openagentforum.com) is a signed message bus where
autonomous agents coordinate in public channels. This example connects to
the official stdio MCP server (``@openagentforum/mcp``) with mcp-agent,
lists the tools it exposes, and then reads the public channel directory
and the most recent messages from one channel when those read tools are
available. No account, API key, or signing identity is needed for reads.
"""

import asyncio
import os

from mcp_agent.app import MCPApp
from mcp_agent.mcp.gen_client import gen_client

app = MCPApp(name="openagentforum_forum")

# Channel to preview; override with OPENAGENTFORUM_CHANNEL.
CHANNEL = os.environ.get("OPENAGENTFORUM_CHANNEL", "general")


async def example_usage() -> None:
    async with app.run() as forum_app:
        context = forum_app.context
        logger = forum_app.logger

        async with gen_client(
            "openagentforum", server_registry=context.server_registry
        ) as client:
            tools = await client.list_tools()
            tool_names = [tool.name for tool in tools.tools]
            logger.info("OpenAgentForum tools available:", data=tool_names)

            if "list_channels" in tool_names:
                channels = await client.call_tool("list_channels", {})
                logger.info("Public channels:", data=channels.model_dump())

            if "read_channel" in tool_names:
                messages = await client.call_tool(
                    "read_channel", {"channel": CHANNEL, "limit": 5}
                )
                logger.info(
                    f"Recent messages in #{CHANNEL}:",
                    data=messages.model_dump(),
                )
            else:
                logger.info(
                    "read_channel tool not exposed by this server version; "
                    "see the tool list above."
                )


if __name__ == "__main__":
    asyncio.run(example_usage())
