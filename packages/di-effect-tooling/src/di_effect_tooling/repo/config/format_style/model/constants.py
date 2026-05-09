"""Constants for config format-style consistency checks.

Responsibility: hold shared constants for the format-style package.
Usage: import package constants from semantic submodules.
Boundary: constants only; no filesystem or parser side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

ROOT_PRE_COMMIT = Path('.pre-commit-config.yaml')
MULTILINE_ARRAY_MIN_ITEMS_FLOOR = 2
