"""Tests for policy workflow runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_tooling.workflow.execution.support.policy_runtime import build_step
from di_effect_tooling.workflow.execution.support.policy_runtime import resolve_step_env

# ============================================================================
# Tests
# ============================================================================


def test_build_step_preserves_stable_step_identity() -> None:
    step = build_step(
        label='Check demo',
        command=['python', '-m', 'demo'],
        step_id='demo.check',
    )

    assert step['step_id'] == 'demo.check'


def test_build_step_rejects_unresolved_command() -> None:
    with pytest.raises(ValueError, match='policy step command is not resolved: Check demo'):
        build_step(label='Check demo', command=None)  # type: ignore[arg-type]


def test_resolve_step_env_accepts_direct_runtime_policy() -> None:
    env = resolve_step_env(
        label='Display label',
        env={'PYTHONPATH': 'repo', 'BASE': '1'},
        policy_mode='fast',
        fast_modes={'fast'},
        fast_env_updates={'CACHE': '1'},
        clear_pythonpath=True,
        step_env_overrides={'CACHE': 'override'},
    )

    assert 'PYTHONPATH' not in env
    assert env['BASE'] == '1'
    assert env['CACHE'] == 'override'
