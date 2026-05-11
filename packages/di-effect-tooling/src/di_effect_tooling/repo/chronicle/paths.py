"""Chronicle path constants.

Responsibility: own Chronicle filesystem path constants without importing runtime fallback logic.
Usage: import from control-plane and chronicle resolution code that only needs stable paths.
Boundary: constants only; no filesystem reads, fallback selection, or runtime coupling.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

CHRONICLE_PATH_DEFAULT = 'var/system/chronicle.jsonl'
CHRONICLE_JSONL_REL = Path(CHRONICLE_PATH_DEFAULT)
