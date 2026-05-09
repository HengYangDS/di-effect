"""Tests for canonical Temporal autonomy command builders."""

# ============================================================================
# Imports
# ============================================================================

import sys

import pytest

import di_effect_orchestration.workers.temporal.autonomy.commands as module

# ============================================================================
# Tests
# ============================================================================


def test_build_single_agent_cycle_command_uses_canonical_flags() -> None:
    command = module.build_single_agent_cycle_command(
        python_executable=sys.executable,
        cycle_stage='architect',
        profile='interactive',
        verify_mode='full',
        executor_mode='scheduled',
        invocation_trigger='periodic',
        invocation_reason='event_gap_reconcile',
        disable_curator_role=True,
    )
    assert command[:4] == [
        'di-effect',
        'repo',
        'autonomy',
        'single-agent',
    ]
    assert '--executor-mode' in command
    assert '--cycle-executor-mode' not in command
    assert 'scheduled' in command
    assert '--disable-curator-role' in command
    assert 'event_gap_reconcile' in command


def test_build_opportunity_discovery_command_enables_discovery() -> None:
    command = module.build_opportunity_discovery_command(
        python_executable=sys.executable,
        profile='interactive',
        invocation_trigger='event',
        invocation_reason='manual_discovery',
        cycle_dry_run=True,
    )
    assert '--stage' in command
    assert 'scout' in command
    assert '--enable-opportunity-discovery' in command
    assert '--dry-run' in command
    assert 'manual_discovery' in command


def test_build_learning_tune_command_uses_bundle_runner() -> None:
    command = module.build_learning_tune_command(
        invocation_trigger='manual',
        invocation_reason='manual_learning',
    )
    assert command[:4] == [
        'di-effect',
        'repo',
        'opportunity',
        'learning-tune',
    ]
    assert '--profile' in command
    assert 'unattended' in command
    assert '--invocation-trigger' in command
    assert 'manual' in command
    assert 'manual_learning' in command
    assert '--keep-going' in command
    assert '--fail-fast' not in command


def test_build_learning_tune_command_supports_fail_fast_and_profile_override() -> None:
    command = module.build_learning_tune_command(
        invocation_trigger='manual',
        invocation_reason='learning_override',
        profile=' Interactive ',
        fail_fast=True,
    )

    assert command[:4] == [
        'di-effect',
        'repo',
        'opportunity',
        'learning-tune',
    ]
    assert '--profile' in command
    assert 'interactive' in command
    assert '--fail-fast' in command
    assert '--keep-going' not in command


def test_resolve_single_agent_executor_mode_rejects_invalid_token() -> None:
    with pytest.raises(ValueError):
        module.resolve_single_agent_executor_mode('invalid')
