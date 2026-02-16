"""Collection helpers with optional bidict."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_core.optional import optional

# ============================================================================
# Types and Constants
# ============================================================================

BIDICT = optional('bidict')

# ============================================================================
# Public API
# ============================================================================


def bidict(*args: Any, **kwargs: Any) -> Any:
    """Create a bidict instance (requires bidict)."""
    module = BIDICT.require('bidict')
    return module.bidict(*args, **kwargs)
