"""Tests for functor/monad law helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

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


def test_functor_identity_violation():
    box = Box(2)

    def bad_map(instance, _fn):
        return Box(instance.value + 1)

    with pytest.raises(AssertionError, match='functor identity'):
        assert_functor_identity(box, bad_map, _run_fn)


def test_functor_composition_violation():
    box = Box(2)

    def bad_map(instance, fn):
        return Box(fn(instance.value) + 1)

    with pytest.raises(AssertionError, match='functor composition'):
        assert_functor_composition(box, bad_map, _run_fn, lambda v: v + 1, lambda v: v * 2)


def test_monad_left_identity_violation():
    def pure(value):
        return Box(value)

    def bad_bind(instance, _fn):
        return Box(instance.value + 2)

    with pytest.raises(AssertionError, match='monad left identity'):
        assert_monad_left_identity(3, pure, bad_bind, _run_fn, lambda v: Box(v + 1))


def test_monad_right_identity_violation():
    def pure(value):
        return Box(value)

    def bad_bind(instance, _fn):
        return Box(instance.value + 2)

    with pytest.raises(AssertionError, match='monad right identity'):
        assert_monad_right_identity(Box(3), pure, bad_bind, _run_fn)


def test_monad_associativity_violation():
    def bad_bind(instance, fn):
        return Box(fn(instance.value).value + 1)

    with pytest.raises(AssertionError, match='monad associativity'):
        assert_monad_associativity(
            Box(3),
            bad_bind,
            _run_fn,
            lambda v: Box(v + 1),
            lambda v: Box(v * 2),
        )
