"""Tests for functor/monad law helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_test.laws import assert_functor_composition
from di_effect_test.laws import assert_functor_identity
from di_effect_test.laws import assert_monad_associativity
from di_effect_test.laws import assert_monad_left_identity
from di_effect_test.laws import assert_monad_right_identity

# ============================================================================
# Helpers
# ============================================================================


class Box:
    def __init__(self, value):
        self.value = value

    def map(self, fn):
        return Box(fn(self.value))

    def bind(self, fn):
        return fn(self.value)


def _map_fn(instance, fn):
    return instance.map(fn)


def _bind_fn(instance, fn):
    return instance.bind(fn)


def _run_fn(instance, _ctx=None):
    return instance.value


# ============================================================================
# Tests
# ============================================================================


def test_functor_laws():
    box = Box(2)

    def f(value):
        return value + 1

    def g(value):
        return value * 3

    assert_functor_identity(box, _map_fn, _run_fn)
    assert_functor_composition(box, _map_fn, _run_fn, f, g)


def test_monad_laws():
    def pure(value):
        return Box(value)

    def f(value):
        return Box(value + 1)

    def g(value):
        return Box(value * 2)

    box = Box(3)
    assert_monad_left_identity(3, pure, _bind_fn, _run_fn, f)
    assert_monad_right_identity(box, pure, _bind_fn, _run_fn)
    assert_monad_associativity(box, _bind_fn, _run_fn, f, g)
