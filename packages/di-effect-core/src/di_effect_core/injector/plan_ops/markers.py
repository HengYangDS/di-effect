"""Computation preparation helpers.

Responsibility: Normalize computations and enforce marker rules so contracts are respected early.
Usage: Use before running or compiling computations.
Boundary: No execution or plan compilation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Any
from typing import Callable
from typing import Union
from typing import cast

from di_effect_core.computation._shared import _normalize_marker_mode
from di_effect_core.computation.core import Computation
from di_effect_core.result.base import Result

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'prepare_computation',
    'require_markers',
]

# ============================================================================
# Types and Constants
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.injector.protocols import InjectorContext

_ResultCallable = Callable[..., Result[Any, Any]]

# ============================================================================
# Public API
# ============================================================================


def prepare_computation(
    injector: 'InjectorContext',
    computation: Union[Computation, Callable[..., Any]],
) -> Computation:
    """Normalize and validate a computation for execution.

    Args:
        injector (InjectorContext): Injector providing marker policy.
        computation (Union[Computation, Callable[..., Any]]): Computation or callable to normalize.

    Returns:
        Computation: Computation instance ready for execution.

    Raises:
        TypeError: If computation is neither a Computation nor a callable.

    Examples:
        >>> computation = prepare_computation(injector, computation)
    """
    if isinstance(computation, Computation):
        normalized = computation
    elif callable(computation):
        callable_computation = cast(_ResultCallable, computation)
        normalized = Computation.from_function(
            callable_computation,
            strict=False,
        )
    else:
        raise TypeError('Computation must be a Computation or callable')
    require_markers(injector, normalized)
    return normalized


def require_markers(injector: 'InjectorContext', computation: Computation) -> None:
    """Enforce marker policy for a computation.

    Args:
        injector (InjectorContext): Injector providing marker policy and diagnostics.
        computation (Computation): Computation to validate.

    Examples:
        >>> require_markers(injector, computation)
    """
    mode = _normalize_marker_mode(injector._config.strict_markers)
    if mode == 'off':
        return
    diagnostics = None
    if injector._config.diagnostics_level == 'debug':
        diagnostics = {'graph': injector._graph.get_statistics().to_dict()}
    if mode == 'warn':
        computation.warn_markers(
            diagnostics_level=injector._config.diagnostics_level,
            diagnostics=diagnostics,
        )
        return
    computation.require_markers(
        diagnostics_level=injector._config.diagnostics_level,
        diagnostics=diagnostics,
    )
