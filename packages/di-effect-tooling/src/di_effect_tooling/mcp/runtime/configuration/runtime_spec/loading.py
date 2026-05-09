"""MCP runtime-spec loading.

Responsibility: resolve, load, and merge packaged MCP runtime defaults with repo overrides.
Usage: import from CLI/runtime entrypoints and focused tests.
Boundary: config loading only; runtime-spec state and schema live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Union

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_stdlib.config.loaders.formats.toml import parse_toml_mapping
from di_effect_tooling.config.files import load_config_mapping
from di_effect_tooling.config.files import resolve_config_path
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.model import McpRuntimeSpec
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.schema import _merge_spec
from di_effect_tooling.mcp.runtime.templating.pkgdata_access import read_mcp_pkgdata_text
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_RUNTIME_CONFIG_ENV = 'DI_EFFECT_MCP_RUNTIME_CONFIG'
DEFAULT_RUNTIME_CONFIG_REL = Path('.config') / 'tooling' / 'mcp' / 'runtime.toml'
_RESOURCE_NAME = 'runtime.toml'

# ============================================================================
# Public API
# ============================================================================


def resolve_runtime_config_path(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
    env_key: str = DEFAULT_RUNTIME_CONFIG_ENV,
    default_rel: Path = DEFAULT_RUNTIME_CONFIG_REL,
) -> Optional[Path]:
    """Resolve the MCP runtime config path when present."""
    if path is not None:
        return resolve_config_path(path, base=root)
    env_raw = os.environ.get(env_key)
    if env_raw is not None:
        env_value = env_raw.strip()
        if not env_value:
            raise ConfigError('Empty MCP runtime config path override', key=env_key)
        return Path(env_value).expanduser().resolve()
    base = root or repo_root()
    candidate = (base / default_rel).resolve()
    if candidate.exists():
        return candidate
    return None


def load_runtime_overrides(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
) -> Dict[str, object]:
    """Load runtime overrides from a config file when available."""
    resolved = resolve_runtime_config_path(path, root=root)
    if resolved is None:
        return {}
    return load_config_mapping(resolved, section=None, base=root)


def load_mcp_runtime_spec(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
) -> McpRuntimeSpec:
    """Load and merge the MCP runtime spec."""
    base = _load_base_spec()
    overrides = load_runtime_overrides(path, root=root)
    merged = _merge_spec(base, overrides)
    return McpRuntimeSpec.from_mapping(merged)


# ============================================================================
# Private Helpers
# ============================================================================


def _load_base_spec() -> Dict[str, object]:
    data = _load_resource_mapping(_RESOURCE_NAME)
    if not isinstance(data, Mapping):
        raise ConfigError('MCP runtime config must be a mapping')
    return dict(data)


def _load_resource_mapping(name: str) -> Mapping[str, object]:
    text = read_mcp_pkgdata_text(
        name,
        required=True,
        missing_prefix='Missing MCP runtime resource',
    )
    if text is None:
        message = f'Missing MCP runtime resource: {name}'
        raise FileNotFoundError(message)
    try:
        return parse_toml_mapping(text)
    except TypeError as exc:
        raise ConfigError('MCP runtime resource must be a mapping', key=name) from exc
