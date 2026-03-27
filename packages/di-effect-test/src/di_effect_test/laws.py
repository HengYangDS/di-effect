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
    """Verify map(identity) == identity.

    Args:
        instance (Any): Functor instance under test.
        map_fn (Callable[[Any, Callable[[Any], Any]], Any]): Mapping function under test.
        run_fn (Callable[[Any, Any], Any]): Runner that extracts comparable values.
        ctx (Any): Optional execution context for `run_fn`.

    Raises:
        AssertionError: If the law is violated.
    """

    def identity(value: Any) -> Any:
        return value

    left = run_fn(map_fn(instance, identity), ctx)
    right = run_fn(instance, ctx)
    if left != right:
        raise AssertionError('functor identity law violated')


def assert_functor_composition(
    instance: Any,
    map_fn: Callable[[Any, Callable[[Any], Any]], Any],
    run_fn: Callable[[Any, Any], Any],
    f: Callable[[Any], Any],
    g: Callable[[Any], Any],
    ctx: Any = None,
) -> None:
    """Verify map(g) ∘ map(f) == map(g ∘ f).

    Args:
        instance (Any): Functor instance under test.
        map_fn (Callable[[Any, Callable[[Any], Any]], Any]): Mapping function under test.
        run_fn (Callable[[Any, Any], Any]): Runner that extracts comparable values.
        f (Callable[[Any], Any]): First mapped function.
        g (Callable[[Any], Any]): Second mapped function.
        ctx (Any): Optional execution context for `run_fn`.

    Raises:
        AssertionError: If the law is violated.
    """
    left = run_fn(map_fn(map_fn(instance, f), g), ctx)
    right = run_fn(map_fn(instance, lambda value: g(f(value))), ctx)
    if left != right:
        raise AssertionError('functor composition law violated')


def assert_monad_left_identity(
    value: Any,
    pure: Callable[[Any], Any],
    bind: Callable[[Any, Callable[[Any], Any]], Any],
    run_fn: Callable[[Any, Any], Any],
    f: Callable[[Any], Any],
    ctx: Any = None,
) -> None:
    """Verify pure(a).flat_map(f) == f(a).

    Args:
        value (Any): Input value used to build the monad.
        pure (Callable[[Any], Any]): Monad pure/return operation.
        bind (Callable[[Any, Callable[[Any], Any]], Any]): Monad bind/flat_map operation.
        run_fn (Callable[[Any, Any], Any]): Runner that extracts comparable values.
        f (Callable[[Any], Any]): Function used in the bind law.
        ctx (Any): Optional execution context for `run_fn`.

    Raises:
        AssertionError: If the law is violated.
    """
    left = run_fn(bind(pure(value), f), ctx)
    right = run_fn(f(value), ctx)
    if left != right:
        raise AssertionError('monad left identity law violated')


def assert_monad_right_identity(
    instance: Any,
    pure: Callable[[Any], Any],
    bind: Callable[[Any, Callable[[Any], Any]], Any],
    run_fn: Callable[[Any, Any], Any],
    ctx: Any = None,
) -> None:
    """Verify m.flat_map(pure) == m.

    Args:
        instance (Any): Monad instance under test.
        pure (Callable[[Any], Any]): Monad pure/return operation.
        bind (Callable[[Any, Callable[[Any], Any]], Any]): Monad bind/flat_map operation.
        run_fn (Callable[[Any, Any], Any]): Runner that extracts comparable values.
        ctx (Any): Optional execution context for `run_fn`.

    Raises:
        AssertionError: If the law is violated.
    """
    left = run_fn(bind(instance, pure), ctx)
    right = run_fn(instance, ctx)
    if left != right:
        raise AssertionError('monad right identity law violated')


def assert_monad_associativity(
    instance: Any,
    bind: Callable[[Any, Callable[[Any], Any]], Any],
    run_fn: Callable[[Any, Any], Any],
    f: Callable[[Any], Any],
    g: Callable[[Any], Any],
    ctx: Any = None,
) -> None:
    """Verify (m.flat_map(f)).flat_map(g) == m.flat_map(lambda x: f(x).flat_map(g)).

    Args:
        instance (Any): Monad instance under test.
        bind (Callable[[Any, Callable[[Any], Any]], Any]): Monad bind/flat_map operation.
        run_fn (Callable[[Any, Any], Any]): Runner that extracts comparable values.
        f (Callable[[Any], Any]): First bound function.
        g (Callable[[Any], Any]): Second bound function.
        ctx (Any): Optional execution context for `run_fn`.

    Raises:
        AssertionError: If the law is violated.
    """
    left = run_fn(bind(bind(instance, f), g), ctx)
    right = run_fn(bind(instance, lambda value: bind(f(value), g)), ctx)
    if left != right:
        raise AssertionError('monad associativity law violated')
