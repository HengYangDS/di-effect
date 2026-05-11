"""Metadata registry scope and value-type contracts.

Responsibility: define allowed metadata scopes and declared registry value types.
Usage: import when building a registry catalog or validating metadata scope/type usage.
Boundary: contract constants only; no loading, parsing, or validation behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from typing_extensions import Final

# ============================================================================
# Types and Constants
# ============================================================================

ALLOWED_METADATA_SCOPES: Final[Tuple[str, ...]] = ('pipeline', 'step')
ALLOWED_METADATA_TYPES: Final[Tuple[str, ...]] = (
    'str',
    'int',
    'float',
    'bool',
    'dict',
    'list[str]',
    'enum',
)
