"""Tests for di_effect_tooling.cli.inventory helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli import inventory

# ============================================================================
# Tests
# ============================================================================


def test_first_sentence_preserves_dot_prefixed_tokens():
    text = (
        'Sync .env.tools.local structure from .env.tools.example while preserving '
        'local values.'
    )
    assert inventory._first_sentence(text) == text  # noqa: SLF001


def test_first_sentence_treats_decimal_points_as_non_terminal():
    text = 'Run on Python 3.12 and verify gates. Continue with rollout.'
    assert inventory._first_sentence(text) == 'Run on Python 3.12 and verify gates.'  # noqa: SLF001
