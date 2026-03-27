"""Tests for stdlib text section helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_stdlib.text.sections as sections

# ============================================================================
# Tests
# ============================================================================


def test_find_section():
    lines = ['[one]', 'a=1', '', '[two]', 'b=2']
    assert sections.find_section(lines, 'one') == (0, 3)
    assert sections.find_section(lines, 'two') == (3, 5)
    assert sections.find_section(lines, 'missing') == (-1, -1)


def test_require_section_raises():
    with pytest.raises(ValueError):
        sections.require_section(['[x]'], 'missing')


def test_require_section_success():
    lines = ['[one]', 'a=1']
    assert sections.require_section(lines, 'one') == (0, 2)
