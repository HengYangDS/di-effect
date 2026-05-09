"""Configuration source layer contracts.

Responsibility: Define shared layer contracts for config sources so typing stays consistent.
Usage: Use when passing named config layers to source builders.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

LayerSpec = Tuple[str, Mapping[str, Any]]
