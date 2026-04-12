"""Metadata registry loading helpers.

Responsibility: Load registry definitions from TOML sources.
Usage: Use to construct registries from packaged or custom files.
Boundary: No registry defaults or validation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.resources import files
from di_effect_data.metadata_registry.constants import _REGISTRY_PACKAGE
from di_effect_data.metadata_registry.constants import _REGISTRY_PATH
from di_effect_data.metadata_registry.registry import MetadataRegistry
from di_effect_stdlib.config.loaders.files import load_toml_mapping

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_policy_registry',
]

# ============================================================================
# Public API
# ============================================================================


def load_policy_registry(path: Optional[str] = None) -> MetadataRegistry:
    """Load policy registry from TOML.

    Args:
        path (Optional[str]): Optional filesystem path overriding the packaged registry.

    Returns:
        MetadataRegistry: Loaded metadata registry instance.
    """
    if path:
        data = load_toml_mapping(path, encoding='utf-8')
    else:
        resource = files(_REGISTRY_PACKAGE)
        for part in _REGISTRY_PATH:
            resource = resource.joinpath(part)
        data = load_toml_mapping(resource, encoding='utf-8')
    return MetadataRegistry.from_mapping(data)
