"""OpenSpec capability-profile data models."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class CapabilityProfile:
    """Tracked support metadata for one live capability."""

    capability: str
    family: str
    owner_object: str
    primary_invariant: str
    routing_question: str
    decision_axes: Tuple[str, ...]
    recommended_facets: Dict[str, Tuple[str, ...]]
    profile_path: str = ''


@frozen
class CapabilityFamily:
    """Tracked support metadata for one capability family."""

    family: str
    description: str
    catalog_path: str = ''
