"""Loading helpers for MCP assembly config.

Responsibility: Resolve config paths, load raw mappings, and construct the assembly model.
Usage: Import from `di_effect_tooling.mcp.runtime.assembly`.
Boundary: Filesystem/config loading only; normalization and model logic live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Union

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.config.files import load_config_mapping
from di_effect_tooling.config.files import resolve_config_path
from di_effect_tooling.config.mcp import DEFAULT_ASSEMBLY_CONFIG_ENV
from di_effect_tooling.config.mcp import DEFAULT_ASSEMBLY_CONFIG_REL
from di_effect_tooling.mcp.runtime.assembly.graph import McpAssembly
from di_effect_tooling.mcp.runtime.configuration.component_catalog.loading import load_mcp_catalog
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.assembly import (
    build_assembly_component_mapping,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Public API
# ============================================================================


def resolve_assembly_config_path(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
    env_key: str = DEFAULT_ASSEMBLY_CONFIG_ENV,
    default_rel: Path = DEFAULT_ASSEMBLY_CONFIG_REL,
) -> Path:
    """Resolve MCP assembly config path."""
    if path is not None:
        return resolve_config_path(path, base=root)
    env_raw = os.environ.get(env_key)
    if env_raw is not None:
        value = env_raw.strip()
        if not value:
            raise ConfigError('Empty MCP assembly config path override', key=env_key)
        return Path(value).expanduser().resolve()
    base = root or repo_root()
    candidate = (base / default_rel).resolve()
    if not candidate.exists():
        raise ConfigError(
            'Missing MCP assembly config',
            path=str(candidate),
        )
    return candidate


def load_assembly_mapping(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
) -> Dict[str, object]:
    """Load MCP assembly mapping and inject tracked catalog components."""
    config_path = resolve_assembly_config_path(path, root=root)
    mapping = load_config_mapping(config_path, section=None, base=root)
    if 'components' in mapping:
        raise ConfigError(
            'MCP assembly config must not define inline components; use catalog.toml',
            key='components',
        )
    catalog = load_mcp_catalog(root=root)
    merged = dict(mapping)
    merged['components'] = build_assembly_component_mapping(catalog)
    return merged


def load_mcp_assembly(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
) -> McpAssembly:
    """Load and validate MCP assembly configuration."""
    return McpAssembly.from_mapping(load_assembly_mapping(path, root=root))
