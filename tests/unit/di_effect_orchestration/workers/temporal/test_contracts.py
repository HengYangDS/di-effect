"""Tests for Temporal worker contract helpers."""

# ============================================================================
# Imports
# ============================================================================

from datetime import timedelta

import di_effect_orchestration.workers.temporal.contracts as contracts

# ============================================================================
# Tests
# ============================================================================


def test_resolve_job_temporal_contract_defaults() -> None:
    contract = contracts.resolve_job_temporal_contract(
        job_name='learning-ingest',
        execution_timeout_seconds=3600,
    )
    assert int(contract['run_timeout_seconds']) >= 3600
    assert int(contract['workflow_execution_timeout_seconds']) >= 3600
    assert int(contract['task_timeout_seconds']) > 0
    retry = dict(contract.get('retry') or {})
    assert int(retry.get('maximum_attempts', 0)) >= 1


def test_resolve_single_agent_cycle_contract_supports_long_lived_loop() -> None:
    contract = contracts.resolve_job_temporal_contract(
        job_name='single-agent-cycle',
        execution_timeout_seconds=1800,
    )
    assert int(contract['workflow_execution_timeout_seconds']) > 1800
    assert int(contract['workflow_idle_timeout_seconds']) >= 300
    assert int(contract['workflow_max_lanes_per_run']) >= 1


def test_build_retry_policy_uses_class() -> None:
    captured = {}

    class _RetryPolicy:
        def __init__(self, **kwargs) -> None:  # noqa: ANN003
            captured.update(kwargs)

    policy = contracts.build_retry_policy(
        temporal_contract={
            'retry': {
                'initial_interval_seconds': 5,
                'backoff_coefficient': 2.0,
                'maximum_interval_seconds': 30,
                'maximum_attempts': 2,
                'non_retryable_error_types': ['X'],
            }
        },
        retry_policy_cls=_RetryPolicy,
        timedelta_factory=timedelta,
    )
    assert policy is not None
    assert captured['initial_interval'] == timedelta(seconds=5)
    assert captured['maximum_interval'] == timedelta(seconds=30)
    assert int(captured['maximum_attempts']) == 2


def test_build_retryable_failure_exception() -> None:
    exc = contracts.build_retryable_failure_exception(
        result={'status': 'failed', 'reason': 'command_timed_out'},
        application_error_cls=None,
    )
    assert isinstance(exc, RuntimeError)
    assert 'retryable workflow failure' in str(exc)
