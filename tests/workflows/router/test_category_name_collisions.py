from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import numpy as np
import pytest

from mcp_agent.agents.agent import Agent
from mcp_agent.config import MCPServerSettings
from mcp_agent.workflows.router.router_embedding import EmbeddingRouter


def make_function(name):
    def search():
        """Search a source."""
        return name

    search.__name__ = name
    return search


def make_router(**kwargs):
    registry = MagicMock()
    registry.get_server_config.return_value = MCPServerSettings(name="search")
    embedding = MagicMock()
    embedding.embed = AsyncMock(return_value=np.array([[1.0, 0.0]]))
    return EmbeddingRouter(
        embedding_model=embedding,
        context=SimpleNamespace(server_registry=registry),
        **kwargs,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("collision", ["function", "agent", "server"])
async def test_router_rejects_ambiguous_category_names(collision):
    kwargs = {"functions": [make_function("search")]}
    if collision == "function":
        kwargs["functions"].append(make_function("search"))
    elif collision == "agent":
        kwargs["agents"] = [Agent(name="search", instruction="Search", server_names=[])]
    else:
        kwargs["server_names"] = ["search"]
    router = make_router(**kwargs)
    with pytest.raises(ValueError, match="Duplicate router category name.*search"):
        await router.initialize()
    assert not router.initialized


@pytest.mark.asyncio
async def test_router_keeps_distinct_function_targets():
    functions = [make_function("search_alpha"), make_function("search_beta")]
    router = make_router(functions=functions)
    await router.initialize()
    assert list(router.categories) == ["search_alpha", "search_beta"]
    assert [category.category for category in router.categories.values()] == functions
    assert len(await router.route("request", top_k=2)) == 2
