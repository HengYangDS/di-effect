"""Default metadata registry instances.

Responsibility: Provide default and allow-all registries.
Usage: Import defaults when registry instances are needed.
Boundary: No parsing logic beyond loader calls.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.metadata_registry.loader import load_policy_registry
from di_effect_data.metadata_registry.registry import MetadataRegistry

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ALLOW_ALL_METADATA_REGISTRY',
    'DEFAULT_METADATA_REGISTRY',
]

# ============================================================================
# Module State
# ============================================================================

DEFAULT_METADATA_REGISTRY = load_policy_registry()
ALLOW_ALL_METADATA_REGISTRY = MetadataRegistry.allow_all_registry()
