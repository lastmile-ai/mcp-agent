import json
from types import SimpleNamespace

import httpx
import numpy as np
import pytest
from cohere import Client
from opentelemetry.trace import NoOpTracer

from mcp_agent.workflows.embedding import embedding_cohere


@pytest.mark.parametrize("count", [1, 2])
@pytest.mark.parametrize("typed", [True, False], ids=["by-type", "legacy-floats"])
@pytest.mark.asyncio
async def test_cohere_sdk_response_returns_float_vectors(monkeypatch, count, typed):
    vectors = [[float(i)] * 1024 for i in range(count)]
    requests = []

    def handle(request):
        requests.append(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "id": "test-response",
                "texts": ["text"] * count,
                "embeddings": {"float": vectors} if typed else vectors,
                "response_type": "embeddings_by_type" if typed else "embeddings_floats",
            },
        )

    http_client = httpx.Client(transport=httpx.MockTransport(handle))
    client = Client(api_key="test-key", httpx_client=http_client)
    monkeypatch.setattr(embedding_cohere, "Client", lambda **_: client)
    monkeypatch.setattr(embedding_cohere, "get_tracer", lambda _: NoOpTracer())
    context = SimpleNamespace(
        config=SimpleNamespace(cohere=SimpleNamespace(api_key="test-key"))
    )
    model = embedding_cohere.CohereEmbeddingModel(context=context)

    try:
        result = await model.embed(["text"] * count)
    finally:
        http_client.close()

    np.testing.assert_array_equal(result, np.array(vectors, dtype=np.float32))
    assert result.shape == (count, model.embedding_dim)
    assert result.dtype == np.float32
    assert requests == [
        {
            "texts": ["text"] * count,
            "model": "embed-multilingual-v3.0",
            "input_type": "classification",
            "embedding_types": ["float"],
        }
    ]
