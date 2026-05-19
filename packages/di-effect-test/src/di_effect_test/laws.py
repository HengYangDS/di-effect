"""Law check helpers for functor/monad adapters.

Responsibility: Adapt law check helpers for functor/monad adapters.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable

# ============================================================================
# Public API
# ============================================================================


def assert_functor_identity(
    instance: object,
    map_fn: Callable[[object, Callable[[object], object]], object],
    run_fn: Callable[[object, object], object],
    ctx: object = None,
) -> None:
    """Verify map(identity) == identity."""

    def identity(value: object) -> object:
        return value

    left = run_fn(map_fn(instance, identity), ctx)
    right = run_fn(instance, ctx)
    if left != right:
        raise AssertionError('functor identity law violated')


def assert_functor_composition(
    instance: object,
    map_fn: Callable[[object, Callable[[object], object]], object],
    run_fn: Callable[[object, object], object],
    f: Callable[[object], object],
    g: Callable[[object], object],
    ctx: object = None,
) -> None:
    """Verify map(g) ∘ map(f) == map(g ∘ f)."""
    left = run_fn(map_fn(map_fn(instance, f), g), ctx)
    right = run_fn(map_fn(instance, lambda value: g(f(value))), ctx)
    if left != right:
        raise AssertionError('functor composition law violated')


def assert_monad_left_identity(
    value: object,
    pure: Callable[[object], object],
    bind: Callable[[object, Callable[[object], object]], object],
    run_fn: Callable[[object, object], object],
    f: Callable[[object], object],
    ctx: object = None,
) -> None:
    """Verify pure(a).flat_map(f) == f(a)."""
    left = run_fn(bind(pure(value), f), ctx)
    right = run_fn(f(value), ctx)
    if left != right:
        raise AssertionError('monad left identity law violated')


def assert_monad_right_identity(
    instance: object,
    pure: Callable[[object], object],
    bind: Callable[[object, Callable[[object], object]], object],
    run_fn: Callable[[object, object], object],
    ctx: object = None,
) -> None:
    """Verify m.flat_map(pure) == m."""
    left = run_fn(bind(instance, pure), ctx)
    right = run_fn(instance, ctx)
    if left != right:
        raise AssertionError('monad right identity law violated')


def assert_monad_associativity(
    instance: object,
    bind: Callable[[object, Callable[[object], object]], object],
    run_fn: Callable[[object, object], object],
    f: Callable[[object], object],
    g: Callable[[object], object],
    ctx: object = None,
) -> None:
    """Verify (m.flat_map(f)).flat_map(g) == m.flat_map(lambda x: f(x).flat_map(g))."""
    left = run_fn(bind(bind(instance, f), g), ctx)
    right = run_fn(bind(instance, lambda value: bind(f(value), g)), ctx)
    if left != right:
        raise AssertionError('monad associativity law violated')
