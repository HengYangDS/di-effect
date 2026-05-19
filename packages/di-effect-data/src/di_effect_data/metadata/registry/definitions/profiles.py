"""Metadata registry profile definitions.

Responsibility: define the required-key contract for one named registry profile.
Usage: construct registry-profile requirements while building a registry catalog.
Boundary: profile-definition semantics only; no registry loading or parsing behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class RegistryRequirements:
    """Required-key contract for one registry profile."""

    name: str
    required: tuple[str, ...] = ()
