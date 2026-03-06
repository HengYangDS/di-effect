"""Tests for scripts.maintenance.run_temporal_shadow_worker."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import run_temporal_shadow_worker as module


# ============================================================================
# Tests
# ============================================================================


def test_normalize_command_accepts_sequence() -> None:
    payload = module._normalize_command(['python', '-m', 'x'])  # noqa: SLF001
    assert payload == ['python', '-m', 'x']


def test_normalize_command_rejects_empty() -> None:
    payload = module._normalize_command('   ')  # noqa: SLF001
    assert payload == []


def test_truncate_appends_marker_when_needed() -> None:
    text = 'a' * 30
    output = module._truncate(text, limit=10)  # noqa: SLF001
    assert output.startswith('a' * 10)
    assert '...[truncated]...' in output
