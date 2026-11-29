"""DI helpers that wrap a function as a computation.

Responsibility: Provide thin decorators that build computations, which any injector runs.
Usage: Decorate a function with ``di.injectable`` or ``di.pure``, then run it on an Injector.
Boundary: No injector state; registering, resolving and running belong to the Injector.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from typing import TYPE_CHECKING

from di_effect_core.computation.core import Computation

if TYPE_CHECKING:
    from collections.abc import Callable

    from di_effect_core.result.base import Result

# ============================================================================
# Private Helpers
# ============================================================================


class _DI:
    """The namespace of the two decorators that build computations."""

    __slots__ = ()

    def injectable[E, T](
        self, fn: Callable[..., Result[E, T]]
    ) -> Computation[dict[str, object], E, T]:
        """Wrap a callable in a Computation."""
        return Computation.from_function(fn)

    def pure(self, fn: Callable[..., object]) -> Computation:
        """Wrap a pure callable in a Computation."""
        return Computation.from_pure(fn)


# ============================================================================
# Module State
# ============================================================================

di = _DI()
