from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np
import pytest

from mcp_agent.agents.agent import Agent
from mcp_agent.config import MCPServerSettings
from mcp_agent.workflows.embedding.embedding_base import EmbeddingModel
from mcp_agent.workflows.llm.augmented_llm import AugmentedLLM
from mcp_agent.workflows.router.router_embedding import EmbeddingRouter


class LocalLLM(AugmentedLLM):
    async def generate(self, *args, **kwargs):
        return []

    async def generate_str(self, *args, **kwargs):
        return "unused"

    async def generate_structured(self, *args, **kwargs):
        return None

    async def generate_stream(self, *args, **kwargs):
        if False:
            yield None


class FixedEmbedding(EmbeddingModel):
    @property
    def embedding_dim(self):
        return 2

    async def embed(self, data):
        return np.array([[1.0, 0.0] for _ in data])


@pytest.mark.asyncio
@pytest.mark.parametrize("wrapped", [False, True])
@pytest.mark.parametrize("servers", [[], ["lookup"]])
@pytest.mark.parametrize("dynamic", [False, True])
async def test_router_reads_target_server_metadata(wrapped, servers, dynamic):
    registry = MagicMock()
    registry.get_server_config.return_value = MCPServerSettings(
        name="lookup", description="Lookup service"
    )
    context = SimpleNamespace(
        executor=None, model_selector=None, server_registry=registry
    )
    instruction = (lambda _: "dynamic description") if dynamic else "description"
    agent = Agent(name="target", instruction=instruction, server_names=servers)
    target = LocalLLM(agent=agent, context=context) if wrapped else agent
    router = EmbeddingRouter(
        embedding_model=FixedEmbedding(), agents=[target], context=context
    )
    category = router.get_agent_category(target)
    assert category.category is target
    assert category.description == ("dynamic description" if dynamic else "description")
    assert [server.category for server in category.servers] == servers
    await router.initialize()
    assert router.initialized
    if wrapped:
        results = await router.route("request")
        assert results[0].result is target
