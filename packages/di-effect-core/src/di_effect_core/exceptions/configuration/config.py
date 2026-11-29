"""Configuration-related exception types.

Responsibility: Define errors for configuration failures so failures stay explicit.
Usage: Raise when config validation fails.
Boundary: No logging or formatting side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.exceptions.base import Error

# ============================================================================
# Exceptions
# ============================================================================


class ConfigError(Error):
    """Configuration error with structured context."""

    default_code = "DI-CONFIG-001"
