"""Computation preparation helpers.

Responsibility: Normalize computations and enforce marker rules.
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

from di_effect_core.computation._shared import _normalize_marker_mode
from di_effect_core.computation.core import Computation

if TYPE_CHECKING:
    from di_effect_core.injector.core import Injector

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'prepare_computation',
    'require_markers',
]

# ============================================================================
# Public API
# ============================================================================


def prepare_computation(
    injector: 'Injector',
    computation: Union[Computation, Callable[..., Any]],
) -> Computation:
    if not isinstance(computation, Computation):
        computation = Computation.from_function(computation, strict=False)
    require_markers(injector, computation)
    return computation


def require_markers(injector: 'Injector', computation: Computation) -> None:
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
