"""Exercise the example through the Anthropic adapter without contacting a provider."""

import json
from copy import deepcopy
from unittest.mock import AsyncMock, MagicMock

import pytest
from anthropic.types import ContentBlock, Message, TextBlock, ToolUseBlock, Usage

from examples.basic.history_retrieval.main import (
    INSTRUCTION,
    QUESTION,
    TURNS,
    History,
    ask,
)
from mcp_agent.agents.agent import Agent
from mcp_agent.config import AnthropicSettings
from mcp_agent.workflows.llm.augmented_llm_anthropic import AnthropicAugmentedLLM


def test_references_are_stable_and_scoped_to_one_conversation():
    history = History()
    history.add("Status?", "Ready")
    history.add("Status?", "Delayed")
    messages = history.messages("What changed?")
    refs = [json.loads(m["content"])["history_ref"] for m in messages[1:4:2]]
    assert [json.loads(history.read_history(ref))["answer"] for ref in refs] == [
        "Ready",
        "Delayed",
    ]
    other = History()
    other.add("Status?", "Private")
    assert json.loads(other.read_history(refs[0])) == {
        "error": "Unknown history reference"
    }
    assert history.messages("What changed?", inline=True)[1::2] == [
        {"role": "assistant", "content": "Ready"},
        {"role": "assistant", "content": "Delayed"},
    ]
    assert history.messages("What changed?") == messages


def completion(text, lookup=None):
    blocks: list[ContentBlock] = [TextBlock(type="text", text=text)]
    if lookup:
        blocks.append(
            ToolUseBlock(
                type="tool_use", id="lookup_1", name="read_history", input=lookup
            )
        )
    return Message(
        id="mock",
        type="message",
        role="assistant",
        model="mock-model",
        content=blocks,
        stop_reason="tool_use" if lookup else "end_turn",
        usage=Usage(input_tokens=100, output_tokens=5),
    )


@pytest.mark.asyncio
async def test_only_the_selected_answer_is_returned_for_one_request(mock_context):
    history = History()
    for request, answer in TURNS:
        history.add(request, answer)
    mock_context.config.anthropic = AnthropicSettings(
        api_key="offline", default_model="mock-model"
    )
    mock_context.token_counter = mock_context.human_input_handler = None
    agent = Agent(
        name="notes",
        context=mock_context,
        initialized=True,
        instruction=INSTRUCTION,
        functions=[history.read_history],
    )
    llm = AnthropicAugmentedLLM(agent=agent, context=mock_context)
    llm._log_chat_progress = llm._log_chat_finished = MagicMock()
    llm.history.set([{"role": "user", "content": "unrelated saved history"}])
    sent = []

    async def provider(fn, request):
        payload = deepcopy(request.payload)
        sent.append(payload)
        if len(sent) == 1:
            label = json.loads(payload["messages"][3]["content"])
            return completion("Looking up the schedule.", label)
        return completion("03:15 UTC" if len(sent) == 2 else "Done")

    llm.executor.execute = AsyncMock(side_effect=provider)
    assert await ask(llm, history, QUESTION) == "03:15 UTC"
    assert await ask(llm, history, "Thanks!") == "Done"
    first, second, third = sent
    assert first["tools"][0]["name"] == "read_history"
    assert first["system"] == INSTRUCTION
    assert first["messages"][-1]["content"] == QUESTION
    for request, answer in TURNS:
        assert request in json.dumps(first)
        assert answer not in json.dumps(first)
    assert "unrelated saved history" not in json.dumps(first)
    reply = second["messages"][-1]["content"][0]
    assert reply["type"] == "tool_result" and reply["tool_use_id"] == "lookup_1"
    assert json.loads(reply["content"][0]["text"]) == {"answer": TURNS[1][1]}
    assert all(TURNS[i][1] not in str(second) for i in (0, 2))
    assert "03:15 UTC" not in json.dumps(third)
    assert "Looking up the schedule." not in json.dumps(third)
    assert third["messages"][:6] == first["messages"][:6]
    ref = json.loads(third["messages"][-2]["content"])["history_ref"]
    assert json.loads(history.read_history(ref)) == {"answer": "03:15 UTC"}
    assert "lookup_1" not in json.dumps(third)
    assert third["messages"][-3]["content"] == QUESTION
    assert history.messages("Next", inline=True)[-2]["content"] == "Done"
    assert llm.history.get() == [{"role": "user", "content": "unrelated saved history"}]


@pytest.mark.asyncio
@pytest.mark.parametrize("reason", ["tool_use", "max_tokens"])
async def test_unfinished_response_does_not_create_a_turn(reason):
    history = History()
    llm = AsyncMock()
    llm.generate.return_value = [MagicMock(stop_reason=reason)]
    with pytest.raises(RuntimeError, match="finish the turn"):
        await ask(llm, history, "First question")
    assert history.messages("Retry") == [{"role": "user", "content": "Retry"}]
