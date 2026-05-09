"""MCP component-catalog loading.

Responsibility: resolve and load tracked MCP component-catalog config.
Usage: import from runtime assembly, rendering checks, and focused tests.
Boundary: config IO only; catalog state and schema live in sibling modules.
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
from di_effect_tooling.mcp.runtime.configuration.component_catalog.catalog import McpCatalog
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.keys import (
    DEFAULT_CATALOG_CONFIG_ENV,
)
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.keys import (
    DEFAULT_CATALOG_CONFIG_REL,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Public API
# ============================================================================


def resolve_catalog_config_path(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
    env_key: str = DEFAULT_CATALOG_CONFIG_ENV,
    default_rel: Path = DEFAULT_CATALOG_CONFIG_REL,
) -> Path:
    """Resolve the MCP catalog config path."""
    if path is not None:
        return resolve_config_path(path, base=root)
    env_raw = os.environ.get(env_key)
    if env_raw is not None:
        value = env_raw.strip()
        if not value:
            raise ConfigError('Empty MCP catalog config path override', key=env_key)
        return Path(value).expanduser().resolve()
    base = root or repo_root()
    candidate = (base / default_rel).resolve()
    if not candidate.exists():
        raise ConfigError(
            'Missing MCP catalog config',
            path=str(candidate),
        )
    return candidate


def load_catalog_mapping(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
) -> Dict[str, object]:
    """Load the raw MCP catalog mapping from TOML config."""
    config_path = resolve_catalog_config_path(path, root=root)
    return load_config_mapping(config_path, section=None, base=root)


def load_mcp_catalog(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
) -> McpCatalog:
    """Load and validate the MCP catalog configuration."""
    mapping = load_catalog_mapping(path, root=root)
    return McpCatalog.from_mapping(mapping)
