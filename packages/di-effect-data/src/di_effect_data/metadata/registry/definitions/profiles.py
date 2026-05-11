"""Metadata registry profile definitions.

Responsibility: define the required-key contract for one named registry profile.
Usage: construct registry-profile requirements while building a registry catalog.
Boundary: profile-definition semantics only; no registry loading or parsing behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class RegistryRequirements:
    """Required-key contract for one registry profile."""

    name: str
    required: Tuple[str, ...] = ()
