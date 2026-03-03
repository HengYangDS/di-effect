"""Tests for scripts.ops.mcp_dev_check."""

# ============================================================================
# Imports
# ============================================================================

from scripts.ops import mcp_dev_check

# ============================================================================
# Tests
# ============================================================================


def test_run_steps_returns_zero_when_all_steps_succeed():
    calls = []

    def _ok_step(name):
        def _runner():
            calls.append(name)
            return 0

        return _runner

    steps = [
        ('heal', _ok_step('heal')),
        ('root', _ok_step('root')),
        ('contract', _ok_step('contract')),
    ]
    assert mcp_dev_check._run_steps(steps) == 0  # noqa: SLF001
    assert calls == ['heal', 'root', 'contract']


def test_run_steps_fails_fast_on_first_non_zero():
    calls = []

    def _runner(name, code):
        def _fn():
            calls.append(name)
            return code

        return _fn

    steps = [
        ('heal', _runner('heal', 0)),
        ('root', _runner('root', 1)),
        ('contract', _runner('contract', 0)),
    ]
    assert mcp_dev_check._run_steps(steps) == 1  # noqa: SLF001
    assert calls == ['heal', 'root']
