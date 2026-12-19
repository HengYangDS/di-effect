"""Tests for the text parsing helpers of casting."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import pytest

import di_effect_stdlib.casting.parse as parsing

# ============================================================================
# Tests
# ============================================================================


def test_parsing_module_reload() -> None:
    module = importlib.reload(parsing)
    public = sorted(
        name
        for name, value in vars(module).items()
        if not name.startswith("_") and getattr(value, "__module__", None) == module.__name__
    )

    assert public == [
        "is_empty_or_whitespace",
        "parse_json_safe",
        "parse_list_from_str",
        "strip_or_none",
        "strip_or_raise",
    ]
    assert module.parse_json_safe is parsing.parse_json_safe


def test_strip_helpers() -> None:
    assert parsing.strip_or_raise("  a ", "str") == "a"
    assert parsing.strip_or_none("   ") is None
    with pytest.raises(ValueError):
        parsing.strip_or_raise("   ", "int")


def test_is_empty_or_whitespace() -> None:
    assert parsing.is_empty_or_whitespace("   ") is True
    assert parsing.is_empty_or_whitespace(" x ") is False


def test_parse_json_safe() -> None:
    assert parsing.parse_json_safe('{"a": 1}', dict) == {"a": 1}
    with pytest.raises(TypeError):
        parsing.parse_json_safe('{"a": 1}', list)
    with pytest.raises(ValueError):
        parsing.parse_json_safe('{"a": 1}', dict, max_size=1)


def test_parse_list_from_str() -> None:
    assert parsing.parse_list_from_str('["x", "y"]', ",") == ["x", "y"]
    assert parsing.parse_list_from_str("a, b, c", ",") == ["a", "b", "c"]
    assert parsing.parse_list_from_str("[not json", ",") == ["[not json"]
    assert parsing.parse_list_from_str("   ", ",") == []
