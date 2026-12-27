import numpy as np
import pytest

from mcp_agent.agents.agent import Agent
from mcp_agent.config import Settings
from mcp_agent.core.context import Context
from mcp_agent.mcp.mcp_server_registry import ServerRegistry
from mcp_agent.workflows.embedding.embedding_base import EmbeddingModel, FloatArray
from mcp_agent.workflows.router.router_base import RouterResult
from mcp_agent.workflows.router.router_embedding import EmbeddingRouter


class LocalEmbeddingModel(EmbeddingModel):
    @property
    def embedding_dim(self) -> int:
        return 2

    async def embed(self, data: list[str]) -> FloatArray:
        return np.array(
            [[1, 0] if "preferred" in text else [0, 1] for text in data],
            dtype=np.float32,
        )


def preferred_function(text: str) -> str:
    return text


def other_function(text: str) -> str:
    return text


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["server", "agent", "function"])
@pytest.mark.parametrize("top_k", [0, 1, 2])
@pytest.mark.parametrize("other_first", [False, True])
async def test_specialized_routes_preserve_results(kind, top_k, other_first):
    server_names = (
        ["other_server", "preferred_server"]
        if other_first
        else ["preferred_server", "other_server"]
    )
    settings = Settings(
        mcp={"servers": {name: {"command": "unused"} for name in server_names}}
    )
    context = Context(config=settings, server_registry=ServerRegistry(config=settings))
    agent_names = (
        ("other_agent", "preferred_agent")
        if other_first
        else ("preferred_agent", "other_agent")
    )
    agents = [Agent(name=name, context=context) for name in agent_names]
    functions = (
        [other_function, preferred_function]
        if other_first
        else [preferred_function, other_function]
    )
    expected = {
        "server": ["preferred_server", "other_server"],
        "agent": ["preferred_agent", "other_agent"],
        "function": [preferred_function, other_function],
    }
    router = EmbeddingRouter(
        embedding_model=LocalEmbeddingModel(context=context),
        server_names=server_names,
        agents=agents,
        functions=functions,
        context=context,
    )

    results = await getattr(router, f"route_to_{kind}")("preferred", top_k=top_k)

    assert router.initialized
    assert len(results) == top_k
    for index, result in enumerate(results):
        assert isinstance(result, RouterResult)
        if kind == "agent":
            assert isinstance(result.result, Agent)
            assert result.result.name == expected[kind][index]
        else:
            assert result.result == expected[kind][index]
        assert result.p_score == pytest.approx(1.0 if index == 0 else 0.0)
