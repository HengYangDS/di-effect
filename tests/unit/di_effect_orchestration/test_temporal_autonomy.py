"""Tests for di_effect_orchestration.temporal_autonomy."""

from datetime import timedelta

from di_effect_orchestration import temporal_autonomy as domain


def test_contracts_normalize_job_name_alias() -> None:
    assert domain.normalize_job_name('learning_tune') == 'learning-tune'
    assert domain.normalize_job_name('single-agent-cycle') == 'single-agent-cycle'


def test_contracts_resolve_schedule_workflow_name_template() -> None:
    resolved = domain.resolve_schedule_workflow_name(
        template='di-effect.{job_name}',
        job_name='opportunity_discovery',
    )
    assert resolved == 'di-effect.opportunity-discovery'


def test_schedules_resolve_job_temporal_contract_defaults() -> None:
    contract = domain.resolve_job_temporal_contract(
        job_name='learning-ingest',
        execution_timeout_seconds=3600,
    )
    assert int(contract['run_timeout_seconds']) >= 3600
    assert int(contract['task_timeout_seconds']) > 0
    retry = dict(contract.get('retry') or {})
    assert int(retry.get('maximum_attempts', 0)) >= 1


def test_schedules_build_retry_policy_uses_class() -> None:
    captured = {}

    class _RetryPolicy:
        def __init__(self, **kwargs):  # noqa: ANN003
            captured.update(kwargs)

    policy = domain.build_retry_policy(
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


def test_worker_build_retryable_failure_exception() -> None:
    exc = domain.build_retryable_failure_exception(
        result={'status': 'failed', 'reason': 'command_timed_out'},
        application_error_cls=None,
    )
    assert isinstance(exc, RuntimeError)
    assert 'retryable workflow failure' in str(exc)
