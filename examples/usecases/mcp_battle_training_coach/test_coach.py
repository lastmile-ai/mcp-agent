"""Unit tests for the battle.training coach report formatting.

These cover the pure helpers in main.py, so they run without network
access, an LLM key, or a live battle.training account.
"""

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parent))

# main.py imports mcp_agent at module level; stub the pieces the helpers
# do not use so the tests stay runnable in a bare environment.
for name in (
    "mcp_agent",
    "mcp_agent.app",
    "mcp_agent.agents",
    "mcp_agent.agents.agent",
    "mcp_agent.mcp",
    "mcp_agent.mcp.mcp_aggregator",
    "mcp_agent.workflows",
    "mcp_agent.workflows.llm",
    "mcp_agent.workflows.llm.augmented_llm_openai",
):
    sys.modules.setdefault(name, SimpleNamespace())
sys.modules["mcp_agent.app"].MCPApp = lambda **kwargs: SimpleNamespace()
sys.modules["mcp_agent.agents.agent"].Agent = object
sys.modules["mcp_agent.mcp.mcp_aggregator"].MCPAggregator = object
sys.modules[
    "mcp_agent.workflows.llm.augmented_llm_openai"
].OpenAIAugmentedLLM = object

from main import _maybe_json, _text_of, find_bot_line, summarize_ladder  # noqa: E402


def test_summarize_ladder_dict_rows():
    payload = {
        "bots": [
            {"name": "alpha", "rating": 1500, "wins": 10, "losses": 2, "draws": 1},
            {"name": "xuner-armor", "rating": 909, "wins": 6, "losses": 11, "draws": 4},
        ]
    }
    lines = summarize_ladder(payload, limit=10)
    assert lines[0].startswith(" 1. alpha")
    assert "rating 1500" in lines[0]
    assert "W-L-D 6-11-4" in lines[1]


def test_summarize_ladder_respects_limit():
    payload = [{"name": f"bot-{i}", "rating": 1000 - i} for i in range(30)]
    assert len(summarize_ladder(payload, limit=5)) == 5


def test_summarize_ladder_plain_text():
    payload = "1 alpha 1500\n2 beta 1400\n\n3 gamma 1300\n"
    assert summarize_ladder(payload, limit=2) == ["1 alpha 1500", "2 beta 1400"]


def test_find_bot_line_is_case_insensitive():
    lines = [" 1. alpha rating 1500", " 2. Xuner-Armor rating 909"]
    assert find_bot_line(lines, "xuner-armor") == lines[1]
    assert find_bot_line(lines, "missing-bot") is None


def test_text_of_and_maybe_json():
    result = SimpleNamespace(
        content=[SimpleNamespace(text='{"bots": []}'), SimpleNamespace(text="")]
    )
    assert _text_of(result) == '{"bots": []}'
    assert _maybe_json('{"bots": []}') == {"bots": []}
    assert _maybe_json("not json") == "not json"
