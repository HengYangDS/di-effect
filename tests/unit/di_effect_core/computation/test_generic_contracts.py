"""Verify callable-driven Computation and safe Result types.

Responsibility: Exercise inferred factory and decorator contracts with real callables.
Usage: Run with the native test runner and type checker.
Boundary: No external services or type-checker substitutes.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import assert_type

from di_effect_core.computation.core import Computation
from di_effect_core.result.base import Result
from di_effect_core.result.safe import safe

# ============================================================================
# Tests
# ============================================================================


def test_result_factory_infers_callable_types_and_preserves_subclasses() -> None:
    def number(value: int) -> Result[ValueError, int]:
        if value < 0:
            return Result.failure(ValueError("negative"))
        return Result.success(value + 1)

    def text(value: str) -> Result[LookupError, str]:
        return Result.success(value.upper())

    numeric = Computation.from_function(number, strict=False)
    textual = Computation.from_function(text, strict=False)
    assert_type(numeric, Computation[dict[str, object], ValueError, int])
    assert_type(textual, Computation[dict[str, object], LookupError, str])
    assert numeric.effect.run({"value": 1}).unwrap() == 2
    assert numeric.effect.run({"value": -1}).is_failure()
    assert textual.effect.run({"value": "a"}).unwrap() == "A"

    class Specialized(Computation[dict[str, object], ValueError, int]):
        pass

    assert isinstance(Specialized.from_function(number, strict=False), Specialized)
    assert isinstance(Specialized.from_pure(lambda: 1), Specialized)


def test_pure_factory_preserves_value_type_with_contextual_error_channel() -> None:
    def number(value: int) -> int:
        return value + 1

    numeric: Computation[dict[str, object], ValueError, int] = Computation.from_pure(number)
    assert_type(numeric.effect.run({"value": 1}), Result[ValueError, int])
    assert numeric.effect.run({"value": 1}).unwrap() == 2


def test_safe_preserves_selected_exception_and_callable_value_types() -> None:
    @safe((ValueError,))
    def number(value: int) -> int:
        if value < 0:
            raise ValueError("negative")
        return value + 1

    @safe((LookupError,))
    def text(value: str) -> str:
        return value.upper()

    assert_type(number(1), Result[ValueError, int])
    assert_type(text("a"), Result[LookupError, str])
    assert number(1).unwrap() == 2
    assert number(-1).is_failure()
    assert text("a").unwrap() == "A"
