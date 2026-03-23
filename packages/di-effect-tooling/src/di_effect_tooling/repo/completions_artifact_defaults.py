"""Shared defaults for CLI completion artifact paths.

Responsibility: Provide canonical completion artifact path constants.
Usage: Import constants instead of hard-coded completion artifact strings.
Boundary: Pure constants; no filesystem, process, or network access.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'COMPLETIONS_ARTIFACTS_ROOT',
]

# ============================================================================
# Types and Constants
# ============================================================================

COMPLETIONS_ARTIFACTS_ROOT = 'var/artifacts/completions'
