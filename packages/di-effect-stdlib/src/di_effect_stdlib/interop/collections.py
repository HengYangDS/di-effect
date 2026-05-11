"""Optional collection helpers.

Responsibility: Expose small collection adapters behind optional dependencies.
Usage: Use when bidirectional mapping is required.
Boundary: No collection protocol ownership beyond thin adapters.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.dependencies import stdlib_optional_dependency
from di_effect_stdlib.registry import DEPENDENCY_BIDICT

# ============================================================================
# Types and Constants
# ============================================================================

_BIDICT = stdlib_optional_dependency(DEPENDENCY_BIDICT)

# ============================================================================
# Public API
# ============================================================================


def bidict(*args: object, **kwargs: object) -> object:
    """Create a bidict instance (requires bidict)."""
    module = _BIDICT.require('di_effect_stdlib.interop.collections.bidict')
    return module.bidict(*args, **kwargs)
