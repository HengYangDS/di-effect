"""Tests for observability decorators."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.observability.decorators import timed

# ============================================================================
# Helpers
# ============================================================================


class DummyCollector:
    def __init__(self):
        self.calls = []

    def record_duration(self, name, duration_ms, tags=None, documentation=''):
        self.calls.append((name, duration_ms))


# ============================================================================
# Tests
# ============================================================================


def test_timed_records_duration_sync():
    collector = DummyCollector()
    logged = []

    class DummyLogger:
        def info(self, name, **kwargs):
            logged.append((name, kwargs))

    @timed('work', collector=collector, logger=DummyLogger())
    def work():
        return 3

    assert work() == 3
    assert work() == 3
    assert collector.calls
    assert logged


def test_timed_records_without_logger():
    collector = DummyCollector()

    @timed('work_no_logger', collector=collector, logger=None)
    def work():
        return 'ok'

    assert work() == 'ok'
    assert collector.calls


@pytest.mark.asyncio
async def test_timed_records_duration_async():
    collector = DummyCollector()
    logged = []

    class DummyLogger:
        def info(self, name, **kwargs):
            logged.append((name, kwargs))

    @timed('work_async', collector=collector, logger=DummyLogger())
    async def work_async():
        return 5

    result = await work_async()
    assert result == 5
    result = await work_async()
    assert result == 5
    assert collector.calls
    assert logged
