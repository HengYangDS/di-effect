"""Tests for BatchExecutor."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

import pytest

from di_effect_core.runtime.optimization.batch import BatchExecutor

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.asyncio
async def test_batch_execute_one_and_all():
    executor = BatchExecutor(max_concurrent=2)

    async def ok():
        return 1

    async def boom():
        raise ValueError('boom')

    result = await executor.execute_one(ok)
    assert result.is_success()
    assert result.unwrap() == 1

    failed = await executor.execute_one(boom)
    assert failed.is_failure()

    tasks = [ok, boom, ok]
    results = await executor.execute_all(tasks, fail_fast=True)
    assert len(results) == 2
    assert results[0].is_success()
    assert results[1].is_failure()

    await executor.execute_all([ok, asyncio.sleep(0, result=2)])
    stats = executor.get_stats()
    assert stats['total'] >= 4


@pytest.mark.asyncio
async def test_batch_execute_all_no_fail_fast_break_and_reset():
    executor = BatchExecutor(max_concurrent=2)

    async def ok():
        return 1

    def sync_value():
        return 2

    results = await executor.execute_all([ok, sync_value], fail_fast=True)
    assert len(results) == 2
    assert all(result.is_success() for result in results)

    executor.reset_stats()
    stats = executor.get_stats()
    assert stats == {'total': 0, 'successful': 0, 'failed': 0}


@pytest.mark.asyncio
async def test_batch_executor_loop_fallback(monkeypatch):
    executor = BatchExecutor(max_concurrent=1)
    loop = asyncio.get_event_loop()
    if hasattr(asyncio, 'get_running_loop'):
        monkeypatch.setattr(
            asyncio,
            'get_running_loop',
            lambda: (_ for _ in ()).throw(AttributeError()),
        )
    monkeypatch.setattr(asyncio, 'get_event_loop', lambda: loop)

    async def ok():
        return 1

    result = await executor.execute_one(ok)
    assert result.is_success()
