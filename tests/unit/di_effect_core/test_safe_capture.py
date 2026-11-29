"""Tests that safe capture takes every `Exception` but the framework `Error`, by one rule."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.computation.io import IO
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.result.base import Result
from di_effect_core.result.safe import attempt
from di_effect_core.result.safe import captured
from di_effect_core.result.safe import flat_map_safe
from di_effect_core.result.safe import map_safe
from di_effect_core.result.safe import safe

# ============================================================================
# Private Helpers
# ============================================================================


class Plain(Exception):
    """An exception that no built-in family holds."""


def _throw(error: BaseException) -> int:
    raise error


# ============================================================================
# Tests
# ============================================================================


def test_captured_takes_every_exception_but_the_framework_error() -> None:
    assert captured(Plain("p"))
    assert captured(OSError("o"))
    assert not captured(ContractError("c"))
    assert not captured(KeyboardInterrupt())
    assert captured(ValueError("v"), (ValueError,))
    assert not captured(Plain("p"), (ValueError,))


def test_attempt_captures_by_the_rule_and_narrows_on_request() -> None:
    assert attempt(int, "7").unwrap() == 7
    assert isinstance(getattr(attempt(_throw, Plain("p")), "error", None), Plain)
    with pytest.raises(ContractError):
        attempt(_throw, ContractError("c"))
    with pytest.raises(Plain):
        attempt(_throw, Plain("p"), exceptions=(ValueError,))
    with pytest.raises(KeyboardInterrupt):
        attempt(_throw, KeyboardInterrupt())


def test_safe_map_safe_and_flat_map_safe_follow_the_rule() -> None:
    assert safe()(_throw)(Plain("p")).is_failure()
    with pytest.raises(ContractError):
        safe()(_throw)(ContractError("c"))
    success = Result.success(1)
    assert map_safe(success, lambda _: _throw(Plain("p"))).is_failure()
    assert flat_map_safe(success, lambda _: _throw(Plain("p"))).is_failure()
    with pytest.raises(ContractError):
        map_safe(success, lambda _: _throw(ContractError("c")))
    with pytest.raises(ContractError):
        flat_map_safe(success, lambda _: _throw(ContractError("c")))


def test_exceptions_narrow_safe_map_safe_and_flat_map_safe() -> None:
    narrow = (ValueError,)
    success = Result.success(1)
    assert safe(narrow)(_throw)(ValueError("v")).is_failure()
    with pytest.raises(Plain):
        safe(narrow)(_throw)(Plain("p"))
    with pytest.raises(Plain):
        map_safe(success, lambda _: _throw(Plain("p")), narrow)
    with pytest.raises(Plain):
        flat_map_safe(success, lambda _: _throw(Plain("p")), narrow)
    assert map_safe(success, lambda _: _throw(ValueError("v")), narrow).is_failure()


def test_io_from_callable_captures_by_the_rule() -> None:
    assert IO.from_callable(lambda: _throw(Plain("p"))).run().is_failure()
    with pytest.raises(ContractError):
        IO.from_callable(lambda: _throw(ContractError("c"))).run()
