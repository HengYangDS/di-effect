"""Law check helpers for functor/monad adapters.

Responsibility: Adapt law check helpers for functor/monad adapters.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'assert_functor_identity',
    'assert_functor_composition',
    'assert_monad_left_identity',
    'assert_monad_right_identity',
    'assert_monad_associativity',
]

# ============================================================================
# Public API
# ============================================================================


def assert_functor_identity(
    instance: Any,
    map_fn: Callable[[Any, Callable[[Any], Any]], Any],
    run_fn: Callable[[Any, Any], Any],
    ctx: Any = None,
) -> None:
    """Verify map(identity) == identity."""

    def identity(value: Any) -> Any:
        return value

    left = run_fn(map_fn(instance, identity), ctx)
    right = run_fn(instance, ctx)
    assert left == right


def assert_functor_composition(
    instance: Any,
    map_fn: Callable[[Any, Callable[[Any], Any]], Any],
    run_fn: Callable[[Any, Any], Any],
    f: Callable[[Any], Any],
    g: Callable[[Any], Any],
    ctx: Any = None,
) -> None:
    """Verify map(g) ∘ map(f) == map(g ∘ f)."""
    left = run_fn(map_fn(map_fn(instance, f), g), ctx)
    right = run_fn(map_fn(instance, lambda value: g(f(value))), ctx)
    assert left == right


def assert_monad_left_identity(
    value: Any,
    pure: Callable[[Any], Any],
    bind: Callable[[Any, Callable[[Any], Any]], Any],
    run_fn: Callable[[Any, Any], Any],
    f: Callable[[Any], Any],
    ctx: Any = None,
) -> None:
    """Verify pure(a).flat_map(f) == f(a)."""
    left = run_fn(bind(pure(value), f), ctx)
    right = run_fn(f(value), ctx)
    assert left == right


def assert_monad_right_identity(
    instance: Any,
    pure: Callable[[Any], Any],
    bind: Callable[[Any, Callable[[Any], Any]], Any],
    run_fn: Callable[[Any, Any], Any],
    ctx: Any = None,
) -> None:
    """Verify m.flat_map(pure) == m."""
    left = run_fn(bind(instance, pure), ctx)
    right = run_fn(instance, ctx)
    assert left == right


def assert_monad_associativity(
    instance: Any,
    bind: Callable[[Any, Callable[[Any], Any]], Any],
    run_fn: Callable[[Any, Any], Any],
    f: Callable[[Any], Any],
    g: Callable[[Any], Any],
    ctx: Any = None,
) -> None:
    """Verify (m.flat_map(f)).flat_map(g) == m.flat_map(lambda x: f(x).flat_map(g))."""
    left = run_fn(bind(bind(instance, f), g), ctx)
    right = run_fn(bind(instance, lambda value: bind(f(value), g)), ctx)
    assert left == right
