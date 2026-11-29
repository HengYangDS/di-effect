"""Tests that the asynchronous form of the safe API captures by the rule of `attempt`."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

import pytest

from di_effect_core.computation.io import IO
from di_effect_core.concurrency.asyncio import BatchExecutor
from di_effect_core.result.safe import attempt
from di_effect_core.result.safe import attempt_async

# ============================================================================
# Private Helpers
# ============================================================================


class Outside(Exception):
    """An exception that the capture rule does not take."""

    @classmethod
    def throw(cls) -> int:
        raise cls("outside")


async def _value() -> int:
    return 7


async def _captured() -> int:
    raise ValueError("captured")


async def _outside() -> int:
    raise Outside("outside")


# ============================================================================
# Tests
# ============================================================================


def test_attempt_async_captures_what_attempt_captures() -> None:
    assert asyncio.run(attempt_async(_value)).unwrap() == 7
    failure = asyncio.run(attempt_async(_captured))
    assert failure.is_failure()
    assert isinstance(getattr(failure, "error", None), ValueError)
    assert isinstance(getattr(attempt(int, "x"), "error", None), ValueError)


def test_attempt_async_lets_what_attempt_lets_pass() -> None:
    with pytest.raises(Outside):
        asyncio.run(attempt_async(_outside))
    with pytest.raises(Outside):
        attempt(Outside.throw)


def test_io_from_callable_and_execute_one_follow_the_rule() -> None:
    def outside() -> int:
        raise Outside("outside")

    with pytest.raises(Outside):
        IO.from_callable(outside).run()
    with pytest.raises(Outside):
        asyncio.run(BatchExecutor().execute_one(_outside))
    assert asyncio.run(BatchExecutor().execute_one(_captured)).is_failure()
