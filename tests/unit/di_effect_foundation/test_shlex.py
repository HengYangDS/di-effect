"""Tests for shell lexical foundation helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.stdlib.shlex import shell_join

# ============================================================================
# Tests
# ============================================================================


def test_shell_join_quotes_shell_tokens() -> None:
    assert shell_join(['di-effect', 'run task', "quote'inner"]) == (
        "di-effect 'run task' 'quote'\"'\"'inner'"
    )


def test_shell_join_accepts_empty_command() -> None:
    assert shell_join([]) == ''
