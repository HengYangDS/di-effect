"""Metadata registry scope and value-type contracts.

Responsibility: define allowed metadata scopes and declared registry value types.
Usage: import when building a registry catalog or validating metadata scope/type usage.
Boundary: contract constants only; no loading, parsing, or validation behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Final

# ============================================================================
# Types and Constants
# ============================================================================

ALLOWED_METADATA_SCOPES: Final[tuple[str, ...]] = ("pipeline", "step")
ALLOWED_METADATA_TYPES: Final[tuple[str, ...]] = (
    "str",
    "int",
    "float",
    "bool",
    "dict",
    "list[str]",
    "enum",
)
