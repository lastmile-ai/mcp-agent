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


class _YieldingEmbeddingModel:
    embedding_dim = 2

    def __init__(self, fail_on_call: int | None = None):
        self.calls = 0
        self.fail_on_call = fail_on_call

    async def embed(self, data):
        self.calls += 1
        call_num = self.calls
        await asyncio.sleep(0)
        if self.fail_on_call == call_num:
            raise RuntimeError("transient embedding failure")
        return np.array(
            [[1.0, 0.0] if "alpha" in " ".join(data) else [0.0, 1.0] for _ in data],
            dtype=np.float32,
        )


@pytest.mark.asyncio
async def test_concurrent_intent_classifier_lazy_init_succeeds(monkeypatch):
    from mcp_agent.workflows.intent_classifier import (
        intent_classifier_embedding as mod,
    )
    from mcp_agent.workflows.intent_classifier.intent_classifier_base import Intent

    monkeypatch.setattr(mod, "get_tracer", lambda _: NoOpTracer())
    context = SimpleNamespace(tracing_enabled=False)
    model = _YieldingEmbeddingModel()
    classifier = mod.EmbeddingIntentClassifier(
        intents=[
            Intent(name="alpha", description="alpha intent"),
            Intent(name="beta", description="beta intent"),
        ],
        embedding_model=model,
        context=context,
    )

    first, second = await asyncio.gather(
        classifier.classify("alpha"),
        classifier.classify("beta"),
    )
    assert first[0].intent == "alpha"
    assert second[0].intent == "beta"
    assert model.calls == 4  # 2 intents initialized once + 2 classify queries


@pytest.mark.asyncio
async def test_intent_classifier_retry_after_partial_init_failure(monkeypatch):
    from mcp_agent.workflows.intent_classifier import (
        intent_classifier_embedding as mod,
    )
    from mcp_agent.workflows.intent_classifier.intent_classifier_base import Intent

    monkeypatch.setattr(mod, "get_tracer", lambda _: NoOpTracer())
    context = SimpleNamespace(tracing_enabled=False)
    model = _YieldingEmbeddingModel(fail_on_call=2)
    classifier = mod.EmbeddingIntentClassifier(
        intents=[
            Intent(name="alpha", description="alpha intent"),
            Intent(name="beta", description="beta intent"),
        ],
        embedding_model=model,
        context=context,
    )

    with pytest.raises(RuntimeError, match="transient embedding failure"):
        await classifier.initialize()
    assert classifier.initialized is False

    results = await classifier.classify("alpha")
    assert results[0].intent == "alpha"
    assert classifier.initialized is True


@pytest.mark.asyncio
async def test_concurrent_embedding_router_lazy_init_succeeds():
    from mcp_agent.workflows.router.router_embedding import EmbeddingRouter

    def alpha_fn():
        """Handle alpha tasks."""

    def beta_fn():
        """Handle beta tasks."""

    model = _YieldingEmbeddingModel()
    router = EmbeddingRouter(
        embedding_model=model,
        functions=[alpha_fn, beta_fn],
        context=SimpleNamespace(tracing_enabled=False, server_registry=None),
    )

    first, second = await asyncio.gather(
        router.route("alpha"),
        router.route("beta"),
    )
    assert first[0].result is alpha_fn
    assert second[0].result is beta_fn
    assert model.calls == 4  # 2 categories initialized once + 2 route queries
