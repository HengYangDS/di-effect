"""Tests that both run methods share one boundary, typed by their computation."""

# ============================================================================
# Imports
# ============================================================================

import inspect
import typing
from collections.abc import Callable
from typing import Any

import pytest

from di_effect_core.computation.core import Computation
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.injector.variants.core import Injector
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect

# ============================================================================
# Private Helpers
# ============================================================================


def _raw_computation() -> Computation:
    """Return a hand-built computation whose effect returns a value that is not a Result."""
    return Computation(lambda: Result.success(1), Effect(lambda _ctx: 42))


def _return_annotation(method: Callable[..., object]) -> object:
    """Evaluate a method's return annotation, also where the module defers its annotations."""
    names = {"Any": Any, "Callable": Callable, "Computation": Computation, "Result": Result}
    names.update({param.__name__: param for param in method.__type_params__})
    return typing.get_type_hints(method, localns=names)["return"]


# ============================================================================
# Tests
# ============================================================================


def test_injector_run_refuses_a_value_that_is_not_a_result() -> None:
    with pytest.raises(ContractError, match="Computation must return Result"):
        Injector().run(_raw_computation())


def test_injector_run_with_metrics_refuses_a_value_that_is_not_a_result() -> None:
    with pytest.raises(ContractError, match="Computation must return Result"):
        Injector().run_with_metrics(_raw_computation())


@pytest.mark.asyncio
async def test_async_injector_run_refuses_a_value_that_is_not_a_result() -> None:
    with pytest.raises(ContractError, match="Computation must return Result"):
        await AsyncInjector().run(_raw_computation())


@pytest.mark.parametrize(
    "method",
    [Injector.run, AsyncInjector.run],
    ids=["Injector.run", "AsyncInjector.run"],
)
def test_run_is_typed_by_the_errors_and_values_of_its_computation(
    method: Callable[..., object],
) -> None:
    annotation = _return_annotation(method)

    assert typing.get_origin(annotation) is Result
    assert [arg.__name__ for arg in typing.get_args(annotation)] == ["E", "T"]
    assert list(inspect.signature(method).parameters)[1] == "computation"


def test_run_with_metrics_is_typed_by_the_errors_and_values_of_its_computation() -> None:
    result_type, _ = typing.get_args(_return_annotation(Injector.run_with_metrics))

    assert typing.get_origin(result_type) is Result
    assert [arg.__name__ for arg in typing.get_args(result_type)] == ["E", "T"]
