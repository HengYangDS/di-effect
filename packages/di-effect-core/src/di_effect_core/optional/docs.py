"""Optional docs toolchain dependencies.

Responsibility: Declare optional doc build deps for policy tracking.
Usage: Import in docs tooling when needed.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.optional.core import optional

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

_SPHINX = optional('sphinx')
_MYST_PARSER = optional('myst-parser', import_path='myst_parser')
_SPHINX_RTD_THEME = optional('sphinx-rtd-theme', import_path='sphinx_rtd_theme')
