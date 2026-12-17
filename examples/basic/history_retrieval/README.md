# Retrieve previous answers on demand

A user asks about the Birch backup schedule after requesting three
summaries. The earlier requests identify the topics, so the agent can find
the Birch answer without sending the Atlas and Cedar answers to the model.

## Compare the messages offline

Run these commands from the repository root with Python 3.10 or later.
The preview uses only the standard library and prints the messages passed
to the adapter. It does not load model settings or call a provider.

```bash
python examples/basic/history_retrieval/main.py
python examples/basic/history_retrieval/main.py --inline
```

The first command pairs each previous request with an assistant message
containing a `history_ref`. The second shows the original text in its place.
Look for `03:15 UTC` in the inline version. Each process creates fresh IDs.

## Ask the follow-up question

Install the Anthropic integration from the repository root.

```bash
uv sync --extra anthropic
```

Set `ANTHROPIC_API_KEY` and `ANTHROPIC_DEFAULT_MODEL` in your environment
using a model that supports tool calls. The following commands send synthetic
data to the provider and may incur charges.

```bash
uv run --extra anthropic python examples/basic/history_retrieval/main.py --live
uv run --extra anthropic python examples/basic/history_retrieval/main.py --live --inline
```

The expected answer is `03:15 UTC`. With references, the model can pass
the ID next to “Summarize the Birch backup plan.” to the local
`read_history` function. The adapter sends the retrieved answer as a tool
result within the current turn. The model chooses which references to read.

## Reuse the pattern

Create one `History` per conversation and bind its `read_history` method to
the agent. Use the same history for each sequential call to `ask`.
`use_history=False` prevents the adapter from also replaying its own
transcript. Only the new question and final answer join the index. Tool
calls and their results stay together inside the adapter's generation loop.

This example keeps completed text turns in memory. All previous user
requests remain visible, and the model can retrieve any answer in that
conversation in full. Only include data the model is allowed to see.
Short answers, repeated reads, and prompt caching can make inline history
faster or cheaper. The small fixture illustrates message flow.

## Test without an API key

```bash
uv run --extra anthropic python -m pytest -q tests/workflows/llm/test_history_retrieval.py
```

The tests simulate provider responses and exercise the adapter and local
tool dispatch. They check which messages reach the model before a lookup,
after it, and on the next user turn.
