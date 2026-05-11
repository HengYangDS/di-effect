"""Metadata registry defaults.

Responsibility: load packaged or custom registries and expose canonical default catalog instances.
Usage: import the loader or default registries when validating metadata or compiling pipelines.
Boundary: file IO only; catalog parsing and behavior live in sibling `catalog`.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.packaging.resources import files
from di_effect_data.metadata.registry.catalog import MetadataRegistry
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping

# ============================================================================
# Types and Constants
# ============================================================================

_REGISTRY_PACKAGE = 'di_effect_data'
_REGISTRY_PATH = ('pkgdata', 'policy', 'registry.toml')
DEFAULT_METADATA_REGISTRY: MetadataRegistry
ALLOW_ALL_METADATA_REGISTRY: MetadataRegistry

# ============================================================================
# Public API
# ============================================================================


def load_policy_registry(path: Optional[str] = None) -> MetadataRegistry:
    """Load policy registry from TOML."""
    if path:
        data = load_toml_mapping(path, encoding='utf-8')
    else:
        resource = files(_REGISTRY_PACKAGE)
        for part in _REGISTRY_PATH:
            resource = resource.joinpath(part)
        data = load_toml_mapping(resource, encoding='utf-8')
    return MetadataRegistry.from_mapping(data)


# ============================================================================
# Module State
# ============================================================================

globals()['DEFAULT_METADATA_REGISTRY'] = load_policy_registry()
globals()['ALLOW_ALL_METADATA_REGISTRY'] = MetadataRegistry.allow_all_registry()
