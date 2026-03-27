"""Tests for core parsing helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import pytest

import di_effect_core.config.parsing as parsing

# ============================================================================
# Tests
# ============================================================================


def test_parsing_module_reload():
    module = importlib.reload(parsing)
    assert 'parse_json_safe' in module.__all__


def test_strip_helpers():
    assert parsing.strip_or_raise('  a ', 'str') == 'a'
    assert parsing.strip_or_none('   ') is None
    with pytest.raises(ValueError):
        parsing.strip_or_raise('   ', 'int')


def test_is_empty_or_whitespace():
    assert parsing.is_empty_or_whitespace('   ') is True
    assert parsing.is_empty_or_whitespace(' x ') is False


def test_parse_json_safe():
    assert parsing.parse_json_safe('{"a": 1}', dict) == {'a': 1}
    with pytest.raises(TypeError):
        parsing.parse_json_safe('{"a": 1}', list)
    with pytest.raises(ValueError):
        parsing.parse_json_safe('{"a": 1}', dict, max_size=1)


def test_parse_list_from_str():
    assert parsing.parse_list_from_str('["x", "y"]', ',') == ['x', 'y']
    assert parsing.parse_list_from_str('a, b, c', ',') == ['a', 'b', 'c']
    assert parsing.parse_list_from_str('[not json', ',') == ['[not json']
    assert parsing.parse_list_from_str('   ', ',') == []
