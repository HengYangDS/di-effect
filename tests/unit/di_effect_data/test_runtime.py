"""Tests for di_effect_data.runtime helpers."""

import pytest

from di_effect_core.result.core import Failure
from di_effect_core.result.core import Success
from di_effect_core.result.core import UnwrapError
from di_effect_data.runtime import AdapterContext
from di_effect_data.runtime import unwrap_result


def test_unwrap_result_success():
    result = Success(42)
    assert unwrap_result(result) == 42


def test_unwrap_result_failure():
    result = Failure(RuntimeError('boom'))
    with pytest.raises(UnwrapError):
        unwrap_result(result)


def test_adapter_context_normalization():
    ctx = AdapterContext(
        run_id=' run ',
        task_id='task',
        schedule_time='2026-01-31T00:00:00Z',
        attempt=2,
        upstream_tasks=(' a ', 'b'),
    )
    assert ctx.run_id == 'run'
    assert ctx.task_id == 'task'
    assert ctx.schedule_time == '2026-01-31T00:00:00Z'
    assert ctx.attempt == 2
    assert ctx.upstream_tasks == ('a', 'b')


def test_adapter_context_invalid_attempt():
    with pytest.raises(ValueError):
        AdapterContext(attempt=0)


def test_adapter_context_empty_strings_to_none():
    ctx = AdapterContext(run_id=' ', task_id=None, schedule_time=' ')
    assert ctx.run_id is None
    assert ctx.task_id is None
    assert ctx.schedule_time is None
