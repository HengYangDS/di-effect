"""Optional docs toolchain probes.

Responsibility: expose canonical lazy probes for optional doc build dependencies.
Usage: Import in docs tooling when needed.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.optional.probes import core_optional_dependency
from di_effect_core.optional.registry import DEPENDENCY_MYST_PARSER
from di_effect_core.optional.registry import DEPENDENCY_SPHINX
from di_effect_core.optional.registry import DEPENDENCY_SPHINX_RTD_THEME

# ============================================================================
# Types and Constants
# ============================================================================

_SPHINX = core_optional_dependency(DEPENDENCY_SPHINX)
_MYST_PARSER = core_optional_dependency(DEPENDENCY_MYST_PARSER)
_SPHINX_RTD_THEME = core_optional_dependency(DEPENDENCY_SPHINX_RTD_THEME)
