"""Metadata registry constants.

Responsibility: Define shared constants for metadata registry behavior.
Usage: Import level constants for validation messages.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import Final

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'LEVEL_ERROR',
    'LEVEL_WARNING',
]

# ============================================================================
# Types and Constants
# ============================================================================

LEVEL_ERROR: Final[str] = 'error'
LEVEL_WARNING: Final[str] = 'warning'

_ALLOWED_SCOPES: Final[tuple] = ('pipeline', 'step')
_ALLOWED_TYPES: Final[tuple] = (
    'str',
    'int',
    'float',
    'bool',
    'dict',
    'list[str]',
    'enum',
)

_REGISTRY_PACKAGE: Final[str] = 'di_effect_data'
_REGISTRY_PATH: Final[tuple] = ('pkgdata', 'policy', 'registry.toml')
