"""Configuration source type aliases.

Responsibility: Define shared type aliases for config sources so typing stays consistent.
Usage: Use when passing named layers to source builders.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'LayerSpec',
]

# ============================================================================
# Types and Constants
# ============================================================================

LayerSpec = Tuple[str, Mapping[str, Any]]
