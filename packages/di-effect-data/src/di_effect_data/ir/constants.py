"""IR constants and defaults.

Responsibility: Define IR schema versions and default paths.
Usage: Import when producing IR artifacts or CAS paths.
Boundary: No IO or hashing.
"""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import Final

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PIPELINE_IR_SCHEMA_VERSION',
    'QUERY_IR_SCHEMA_VERSION',
    'IR_CAS_ENV',
    'IR_MODE_ENV',
]

# ============================================================================
# Types and Constants
# ============================================================================

PIPELINE_IR_SCHEMA_VERSION: Final[int] = 1
QUERY_IR_SCHEMA_VERSION: Final[int] = 1
IR_CAS_ENV: Final[str] = 'DI_EFFECT_IR_CAS_ROOT'
IR_MODE_ENV: Final[str] = 'DI_EFFECT_IR_MODE'
