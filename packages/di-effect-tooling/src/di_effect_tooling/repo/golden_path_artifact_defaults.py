"""Shared defaults for golden-path artifact paths.

Responsibility: Provide canonical golden-path artifact path constants.
Usage: Import constants instead of hard-coded golden-path artifact strings.
Boundary: Pure constants; no filesystem, process, or network access.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'GOLDEN_PATH_ARTIFACTS_ROOT',
]

# ============================================================================
# Types and Constants
# ============================================================================

GOLDEN_PATH_ARTIFACTS_ROOT = 'var/artifacts/golden_path'
