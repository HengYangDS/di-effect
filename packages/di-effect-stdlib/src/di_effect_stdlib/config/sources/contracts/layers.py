"""Configuration source layer contracts.

Responsibility: Define shared layer contracts for config sources so typing stays consistent.
Usage: Use when passing named config layers to source builders.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import Any

# ============================================================================
# Types and Constants
# ============================================================================

LayerSpec = tuple[str, Mapping[str, Any]]
