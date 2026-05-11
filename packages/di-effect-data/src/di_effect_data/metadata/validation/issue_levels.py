"""Metadata validation issue-level contracts.

Responsibility: define canonical issue levels used across metadata validation workflows.
Usage: import when emitting or interpreting metadata validation issues.
Boundary: contract constants only; no registry loading or validation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import Final

# ============================================================================
# Types and Constants
# ============================================================================

LEVEL_ERROR: Final[str] = 'error'
LEVEL_WARNING: Final[str] = 'warning'
