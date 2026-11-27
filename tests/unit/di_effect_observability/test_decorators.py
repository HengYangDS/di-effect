"""Tests for di_effect_observability.runtime.decorators."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_observability.runtime.decorators import timed

# ============================================================================
# Fakes
# ============================================================================


class DummyCollector:
    def __init__(self) -> None:
        self.calls = []

    def record_duration(
        self,
        name: object,
        duration_ms: object,
        tags: object = None,
        documentation: object = "",
    ) -> None:
        self.calls.append((name, duration_ms))


# ============================================================================
# Tests
# ============================================================================


def test_timed_records_duration_sync() -> None:
    collector = DummyCollector()
    logged = []

    class DummyLogger:
        def info(self, name: object, **kwargs: object) -> None:
            logged.append((name, kwargs))

    @timed("work", collector=collector, logger=DummyLogger())
    def work() -> int:
        return 3

    assert work() == 3
    assert work() == 3
    assert collector.calls
    assert logged


def test_timed_records_without_logger() -> None:
    collector = DummyCollector()

    @timed("work_no_logger", collector=collector, logger=None)
    def work() -> str:
        return "ok"

    assert work() == "ok"
    assert collector.calls


@pytest.mark.asyncio
async def test_timed_records_duration_async() -> None:
    collector = DummyCollector()
    logged = []

    class DummyLogger:
        def info(self, name: object, **kwargs: object) -> None:
            logged.append((name, kwargs))

    @timed("work_async", collector=collector, logger=DummyLogger())
    async def work_async() -> int:
        return 5

    result = await work_async()
    assert result == 5
    result = await work_async()
    assert result == 5
    assert collector.calls
    assert logged
