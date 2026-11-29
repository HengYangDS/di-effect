"""Property-based checks of the functor, monad and choice laws of Effect.

Two effects are equal when they give equal Results for the same context. `di_effect_test.laws`
states the functor and monad laws; choice (`alt`) is associative and has no identity, so this
module states its associativity alone.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable

import pytest
from hypothesis import given
from hypothesis import strategies as st

from di_effect_core.effect.core import Effect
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
_EFFECTS = st.functions(like=lambda ctx: ctx, returns=_RESULTS, pure=True).map(Effect)
_FUNCTIONS = st.functions(like=lambda value: value, returns=st.integers(), pure=True)
_KLEISLI = st.functions(like=lambda value: value, returns=_EFFECTS, pure=True)
_CONTEXTS = st.integers()


# ============================================================================
# Private Helpers
# ============================================================================


def _map(effect: Effect, fn: Callable) -> Effect:
    return effect.map(fn)


def _bind(effect: Effect, fn: Callable) -> Effect:
    return effect.flat_map(fn)


def _run(effect: Effect, ctx: object) -> Result:
    return effect.run(ctx)


# ============================================================================
# Tests
# ============================================================================


@given(_EFFECTS, _CONTEXTS)
def test_map_identity(effect: Effect, ctx: int) -> None:
    assert_functor_identity(effect, _map, _run, ctx)


@given(_EFFECTS, _FUNCTIONS, _FUNCTIONS, _CONTEXTS)
def test_map_composition(effect: Effect, f: Callable, g: Callable, ctx: int) -> None:
    assert_functor_composition(effect, _map, _run, f, g, ctx)


@given(st.integers(), _KLEISLI, _CONTEXTS)
def test_flat_map_left_identity(value: int, k: Callable, ctx: int) -> None:
    assert_monad_left_identity(value, Effect.pure, _bind, _run, k, ctx)


@given(_EFFECTS, _CONTEXTS)
def test_flat_map_right_identity(effect: Effect, ctx: int) -> None:
    assert_monad_right_identity(effect, Effect.pure, _bind, _run, ctx)


@given(_EFFECTS, _KLEISLI, _KLEISLI, _CONTEXTS)
def test_flat_map_associativity(effect: Effect, k: Callable, h: Callable, ctx: int) -> None:
    assert_monad_associativity(effect, _bind, _run, k, h, ctx)


@given(_EFFECTS, _EFFECTS, _EFFECTS, _CONTEXTS)
def test_alt_associativity(first: Effect, second: Effect, third: Effect, ctx: int) -> None:
    assert first.alt(second).alt(third).run(ctx) == first.alt(second.alt(third)).run(ctx)
