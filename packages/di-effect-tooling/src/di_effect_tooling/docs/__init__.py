"""Documentation tooling helpers.

Responsibility: Provide shared documentation path, control-plane, and rollout utilities.
Usage: Import submodules under ``di_effect_tooling.docs.*``.
Boundary: No direct doc build execution on import.
"""

# ============================================================================
# Imports
# ============================================================================

from importlib import import_module
from types import ModuleType
from typing import TYPE_CHECKING
from typing import Final

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from . import catalog
    from . import changed
    from . import control_plane
    from . import manifest
    from . import mdformat
    from . import paths
    from . import rollout

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'catalog',
    'changed',
    'control_plane',
    'manifest',
    'mdformat',
    'paths',
    'rollout',
]

# ============================================================================
# Types and Constants
# ============================================================================

_DOCS_MODULES = frozenset(__all__)

# ============================================================================
# Public API
# ============================================================================


def __getattr__(name: str) -> ModuleType:
    """Lazily import exported documentation helper modules."""
    if name not in _DOCS_MODULES:
        message = f'module {__name__!r} has no attribute {name!r}'
        raise AttributeError(message)
    module = import_module(f'{__name__}.{name}')
    globals()[name] = module
    return module
