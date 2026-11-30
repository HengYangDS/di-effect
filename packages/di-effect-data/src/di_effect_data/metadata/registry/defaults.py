"""Metadata registry defaults.

Responsibility: load packaged or custom registries and expose canonical default catalog instances.
Usage: import the loader or default registries when validating metadata or compiling pipelines.
Boundary: file IO only; catalog parsing and behavior live in sibling `catalog`.
"""

# ============================================================================
# Imports
# ============================================================================

import tomllib
from importlib.resources import files
from pathlib import Path

from di_effect_data.metadata.registry.catalog import MetadataRegistry

# ============================================================================
# Types and Constants
# ============================================================================

_REGISTRY_PACKAGE = "di_effect_data"
_REGISTRY_PATH = ("pkgdata", "policy", "registry.toml")
DEFAULT_METADATA_REGISTRY: MetadataRegistry
ALLOW_ALL_METADATA_REGISTRY: MetadataRegistry

# ============================================================================
# Public API
# ============================================================================


def load_policy_registry(path: str | None = None) -> MetadataRegistry:
    """Load policy registry from TOML."""
    if path:
        data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    else:
        resource = files(_REGISTRY_PACKAGE)
        for part in _REGISTRY_PATH:
            resource = resource.joinpath(part)
        data = tomllib.loads(resource.read_text(encoding="utf-8"))
    return MetadataRegistry.from_mapping(data)


# ============================================================================
# Module State
# ============================================================================

_packaged_registry = load_policy_registry()
globals()["DEFAULT_METADATA_REGISTRY"] = _packaged_registry
globals()["ALLOW_ALL_METADATA_REGISTRY"] = MetadataRegistry.allow_all_registry(
    strict=_packaged_registry.strict
)
