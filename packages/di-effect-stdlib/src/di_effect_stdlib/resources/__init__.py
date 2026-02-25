"""Resource resolution utilities.

Responsibility: Provide resource models and resolver helpers.
Usage: Import resource helpers from this namespace.
Boundary: No CLI wiring or side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.resources.registry import ResourceRegistry
from di_effect_stdlib.resources.resolver import ResolvedResource
from di_effect_stdlib.resources.resolver import ResourceResolver
from di_effect_stdlib.resources.resolver import ResourceResolverConfig
from di_effect_stdlib.resources.resolver import is_cid
from di_effect_stdlib.resources.resolver import is_resource_uri
from di_effect_stdlib.resources.resolver import parse_resource_uri
from di_effect_stdlib.resources.resolver import resolve_resource_path
from di_effect_stdlib.resources.types import ResourceRecord
from di_effect_stdlib.resources.types import ResourceUri

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_resource_registry',
    'ResourceRegistry',
    'ResourceResolver',
    'ResourceResolverConfig',
    'ResolvedResource',
    'ResourceRecord',
    'ResourceUri',
    'is_cid',
    'is_resource_uri',
    'parse_resource_uri',
    'resolve_resource_path',
]

# ============================================================================
# Public API
# ============================================================================


def load_resource_registry(path: str) -> ResourceRegistry:
    """Load a resource registry from JSON.

    Args:
        path (str): Filesystem path to the registry JSON file.

    Returns:
        ResourceRegistry: Parsed resource registry.
    """
    return ResourceRegistry.load_json(path)
