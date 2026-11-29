"""Property-based checks of the functor and monad laws of Result, through `di_effect_test.laws`."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable

import pytest
from hypothesis import given
from hypothesis import strategies as st

from di_effect_core.result.base import Result
from di_effect_test.laws import assert_functor_composition
from di_effect_test.laws import assert_functor_identity
from di_effect_test.laws import assert_monad_associativity
from di_effect_test.laws import assert_monad_left_identity
from di_effect_test.laws import assert_monad_right_identity

# ============================================================================
# Test Data
# ============================================================================

pytestmark = pytest.mark.property

# Failures hold shared instances: an exception compares by identity.
_ERRORS = (ValueError("first"), KeyError("second"))
_RESULTS = st.one_of(
    st.integers().map(Result.success),
    st.sampled_from(_ERRORS).map(Result.failure),
)
_FUNCTIONS = st.functions(like=lambda value: value, returns=st.integers(), pure=True)
_KLEISLI = st.functions(like=lambda value: value, returns=_RESULTS, pure=True)


# ============================================================================
# Private Helpers
# ============================================================================


def _map(result: Result, fn: Callable) -> Result:
    return result.map(fn)


def _bind(result: Result, fn: Callable) -> Result:
    return result.flat_map(fn)


def _run(result: Result, _ctx: object) -> Result:
    return result


# ============================================================================
# Tests
# ============================================================================


@given(_RESULTS)
def test_map_identity(result: Result) -> None:
    assert_functor_identity(result, _map, _run)


@given(_RESULTS, _FUNCTIONS, _FUNCTIONS)
def test_map_composition(result: Result, f: Callable, g: Callable) -> None:
    assert_functor_composition(result, _map, _run, f, g)


@given(st.integers(), _KLEISLI)
def test_flat_map_left_identity(value: int, k: Callable) -> None:
    assert_monad_left_identity(value, Result.success, _bind, _run, k)


@given(_RESULTS)
def test_flat_map_right_identity(result: Result) -> None:
    assert_monad_right_identity(result, Result.success, _bind, _run)


@given(_RESULTS, _KLEISLI, _KLEISLI)
def test_flat_map_associativity(result: Result, k: Callable, h: Callable) -> None:
    assert_monad_associativity(result, _bind, _run, k, h)
