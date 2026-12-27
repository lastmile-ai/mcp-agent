"""Tests for API key format validation in the CLI keys command."""

import pytest

from mcp_agent.cli.commands.keys import PROVIDERS, _mask_key, _validate_key


@pytest.mark.parametrize(
    ("provider", "key"),
    [
        ("openai", "sk-" + "a" * 48),
        ("anthropic", "sk-ant-" + "b" * 80),
        ("google", "c" * 39),
        ("azure", "d" * 32),
        ("bedrock", "A" * 20),
    ],
)
def test_valid_key_formats(provider, key):
    ok, message = _validate_key(provider, key)
    assert ok is True
    assert message == "Valid format"


@pytest.mark.parametrize(
    ("provider", "key"),
    [
        ("openai", "not-a-key"),
        ("anthropic", "sk-ant-short"),
        ("google", "too-short"),
        ("azure", "not-hex!" * 6),
        ("bedrock", "lowercase" * 3),
        ("openai", ""),
    ],
)
def test_invalid_key_formats(provider, key):
    ok, message = _validate_key(provider, key)
    assert ok is False
    assert message.startswith("Invalid format")


@pytest.mark.parametrize("provider", list(PROVIDERS))
def test_trailing_newline_is_rejected(provider):
    """A '$'-anchored pattern used with re.match accepts one trailing newline."""
    examples = {
        "openai": "sk-" + "a" * 48,
        "anthropic": "sk-ant-" + "b" * 80,
        "google": "c" * 39,
        "azure": "d" * 32,
        "bedrock": "A" * 20,
    }
    ok, message = _validate_key(provider, examples[provider] + "\n")
    assert ok is False
    assert message.startswith("Invalid format")


def test_unknown_provider():
    ok, message = _validate_key("unknown", "sk-" + "a" * 48)
    assert ok is False
    assert message == "Unknown provider"


def test_provider_without_pattern():
    provider = "no-pattern"
    PROVIDERS[provider] = {"name": "Test"}
    try:
        ok, message = _validate_key(provider, "anything")
        assert ok is True
        assert message == "No validation available"
    finally:
        del PROVIDERS[provider]


@pytest.mark.parametrize(
    ("key", "expected"),
    [("", ""), ("abcd", "***"), ("sk-12345678", "***5678")],
)
def test_mask_key(key, expected):
    assert _mask_key(key) == expected


@pytest.mark.parametrize("show_chars", [0, -1, -4])
def test_mask_key_never_leaks_key_with_non_positive_show_chars(show_chars):
    """Non-positive show_chars must not expose the key via key[-0:] / key[-(-1):]."""
    assert _mask_key("sk-supersecretkey", show_chars) == "***"
