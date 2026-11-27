"""Tests for Result extensions."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.result.base import Result
from di_effect_core.result.combinators import apply
from di_effect_core.result.combinators import ensure
from di_effect_core.result.combinators import map_or
from di_effect_core.result.combinators import map_or_else
from di_effect_core.result.combinators import swap
from di_effect_core.result.combinators import zip
from di_effect_core.result.combinators import zip_with
from di_effect_core.result.inspectors import inspect_failure
from di_effect_core.result.inspectors import inspect_success

# ============================================================================
# Tests
# ============================================================================


def test_map_or_and_map_or_else() -> None:
    ok = Result.success(2)
    err = Result.failure(ValueError("boom"))

    assert map_or(ok, 0, lambda v: v + 1) == 3
    assert map_or(err, 0, lambda v: v + 1) == 0

    assert map_or_else(ok, lambda: 9, lambda v: v * 3) == 6
    assert map_or_else(err, lambda: 9, lambda v: v * 3) == 9


def test_apply_zip_zip_with_swap_ensure_inspect() -> None:
    ok_val = Result.success(3)
    ok_fn = Result.success(lambda v: v + 2)
    err = Result.failure(ValueError("boom"))

    assert apply(ok_fn, ok_val).unwrap() == 5
    assert apply(err, ok_val).is_failure()
    assert apply(ok_fn, err).is_failure()

    zipped = zip(ok_val, Result.success(4))
    assert zipped.unwrap() == (3, 4)

    zipped_with = zip_with(ok_val, Result.success(4), lambda a, b: a + b)
    assert zipped_with.unwrap() == 7

    swapped = swap(Result.success(ValueError("swap")))
    assert swapped.is_failure()
    assert isinstance(swapped.error, ValueError)

    assert ensure(ok_val, lambda v: v > 10, lambda v: ValueError(str(v))).is_failure()
    assert ensure(err, lambda v: True, lambda v: ValueError("unused")).is_failure()

    seen = {"success": None, "failure": None}
    inspect_success(ok_val, lambda v: seen.__setitem__("success", v))
    inspect_failure(err, lambda e: seen.__setitem__("failure", str(e)))
    assert seen["success"] == 3
    assert seen["failure"] == "boom"


def test_zip_failure_paths_and_metadata() -> None:
    left_fail = Result.failure(ValueError("left"), tracing={"a": 1}, audit={"x": 1})
    right_ok = Result.success(2, tracing={"b": 2}, audit={"y": 2})
    result = zip(left_fail, right_ok)
    assert result is left_fail

    right_fail = Result.failure(ValueError("right"), tracing={"c": 3}, audit={"z": 3})
    merged = zip(Result.success(1, tracing={"a": 1}, audit={"x": 1}), right_fail)
    assert merged.is_failure()
    assert merged.tracing_context["a"] == 1
    assert merged.tracing_context["c"] == 3
    assert merged.audit_metadata["x"] == 1
    assert merged.audit_metadata["z"] == 3


def test_zip_with_failure_and_swap_failure() -> None:
    left_fail = Result.failure(ValueError("left"))
    called = {"value": False}

    def _combine(_a: object, _b: object) -> int:
        called["value"] = True
        return 0

    zipped = zip_with(left_fail, Result.success(2), _combine)
    assert zipped.is_failure()
    assert called["value"] is False

    swapped = swap(Result.failure(ValueError("boom")))
    assert swapped.is_success()
    assert isinstance(swapped.value, ValueError)


def test_ensure_success_and_inspect_noop() -> None:
    ok = Result.success(5)
    ensured = ensure(ok, lambda v: v > 1, lambda v: ValueError(str(v)))
    assert ensured is ok

    seen = {"success": False, "failure": False}
    inspect_success(
        Result.failure(ValueError("boom")), lambda _v: seen.__setitem__("success", True)
    )
    inspect_failure(Result.success(1), lambda _e: seen.__setitem__("failure", True))
    assert seen["success"] is False
    assert seen["failure"] is False
