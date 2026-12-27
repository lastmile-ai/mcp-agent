import asyncio
import contextvars
import importlib
import threading
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
from opentelemetry.trace import NoOpTracer


@pytest.mark.parametrize("provider", ["openai", "cohere"])
@pytest.mark.asyncio
async def test_embedding_request_allows_other_coroutines_to_progress(
    provider, monkeypatch
):
    module = importlib.import_module(
        f"mcp_agent.workflows.embedding.embedding_{provider}"
    )
    name = "OpenAIEmbeddingModel" if provider == "openai" else "CohereEmbeddingModel"
    client = Mock()
    monkeypatch.setattr(
        module, "OpenAI" if provider == "openai" else "Client", lambda **_: client
    )
    monkeypatch.setattr(module, "get_tracer", lambda _: NoOpTracer())
    context = SimpleNamespace(
        config=SimpleNamespace(
            openai=SimpleNamespace(api_key="test-key"),
            cohere=SimpleNamespace(api_key="test-key"),
        )
    )
    model = getattr(module, name)(context=context)
    expected = np.stack(
        [np.zeros(model.embedding_dim), np.ones(model.embedding_dim)]
    ).astype(np.float32)
    request_started = threading.Event()
    heartbeat = threading.Event()
    request_context = contextvars.ContextVar("embedding-request-context")
    token = request_context.set("request-123")

    def request(**kwargs):
        request_started.set()
        assert heartbeat.wait(1), "The embedding request blocked the event loop"
        assert request_context.get() == "request-123"
        if provider == "openai":
            assert kwargs == {
                "model": model.model,
                "input": ["zero", "one"],
                "encoding_format": "float",
            }
            return SimpleNamespace(
                model=model.model,
                usage=None,
                data=[
                    SimpleNamespace(index=1, embedding=expected[1].tolist()),
                    SimpleNamespace(index=0, embedding=expected[0].tolist()),
                ],
            )
        assert kwargs == {
            "texts": ["zero", "one"],
            "model": model.model,
            "input_type": "classification",
            "embedding_types": ["float"],
        }
        return SimpleNamespace(meta=None, embeddings=expected.tolist())

    method = client.embeddings.create if provider == "openai" else client.embed
    method.side_effect = request

    async def other_coroutine():
        while not request_started.is_set():
            await asyncio.sleep(0)
        heartbeat.set()

    try:
        result, _ = await asyncio.gather(
            model.embed(["zero", "one"]), other_coroutine()
        )
        np.testing.assert_array_equal(result, expected)
        assert result.dtype == np.float32
        method.assert_called_once()
    finally:
        request_context.reset(token)
