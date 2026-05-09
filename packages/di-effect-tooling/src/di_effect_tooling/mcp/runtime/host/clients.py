"""MCP client registry helpers.

Responsibility: Provide one canonical host-client registry, path resolution, and selection rules.
Usage: Call resolve_clients, default_client_specs, or repo_local_client_specs in MCP setup flows.
Boundary: Returns path strings and lightweight descriptors only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import pathlib
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import Union

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


def default_client_specs() -> List[Dict[str, str]]:
    """Return the canonical default MCP client descriptors."""
    return [
        {
            'key': spec.key,
            'label': spec.label,
            'config_path': _default_path_for_client(spec),
        }
        for spec in _CLIENT_SPECS
    ]


def repo_local_client_specs(root: Union[os.PathLike, str]) -> List[Dict[str, str]]:
    """Return default repo-local MCP projection targets.

    The neutral ``agentic`` target is the cross-client contract. Host-specific targets are local
    consumer bindings, not repository truth.
    """
    return [
        {
            'key': spec.key,
            'label': spec.label,
            'config_path': _repo_local_path_for_client(spec, root),
            'target_name': spec.target_name,
        }
        for spec in _CLIENT_SPECS
    ]


def repo_local_smoke_client_specs(
    root: Optional[Union[os.PathLike, str]] = None,
) -> List[Dict[str, str]]:
    """Return repo-local smoke-capable client descriptors."""
    specs = []
    for spec in _CLIENT_SPECS:
        if not spec.smoke_enabled:
            continue
        item = {
            'key': spec.key,
            'label': spec.label,
            'smoke_label': f'{spec.label} repo-local MCP smoke',
        }
        if root is not None:
            item['config_path'] = _repo_local_path_for_client(spec, root)
        specs.append(item)
    return specs


def resolve_clients(
    value: Optional[str],
    *,
    overrides: Optional[Dict[str, str]] = None,
    strict: bool = False,
) -> List[Dict[str, str]]:
    """Resolve selected client specs with optional overrides."""
    registry = {str(item['key']): item for item in default_client_specs()}
    selected = _dedupe_clients(_parse_clients(value))
    if not selected:
        selected = [spec.key for spec in _CLIENT_SPECS]
    unknown = [name for name in selected if name not in registry]
    if strict and unknown:
        allowed = ', '.join(sorted(registry.keys()))
        unknown_names = ', '.join(sorted(unknown))
        message = f'Unknown MCP clients: {unknown_names}. Allowed: {allowed}.'
        raise ValueError(message)
    resolved = []
    overrides = overrides or {}
    for name in selected:
        if name not in registry:
            continue
        spec = dict(registry[name])
        if name in overrides:
            spec['config_path'] = overrides[name]
        resolved.append(spec)
    return resolved


def available_client_names() -> List[str]:
    """Return supported client names."""
    return sorted(spec.key for spec in _CLIENT_SPECS)


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ClientSpec:
    """One canonical MCP client registry entry."""

    key: str
    label: str
    target_name: str
    default_env: str
    default_parts: Tuple[str, ...]
    repo_local_parts: Tuple[str, ...]
    smoke_enabled: bool


def _default_path_for_client(spec: _ClientSpec) -> str:
    env_override = os.environ.get(spec.default_env, '').strip()
    if env_override:
        return env_override
    return str(pathlib.Path('~').expanduser().joinpath(*spec.default_parts))


def _repo_local_path_for_client(
    spec: _ClientSpec,
    root: Union[os.PathLike, str],
) -> str:
    return str(pathlib.Path(os.fspath(root)).joinpath(*spec.repo_local_parts))


def _parse_clients(value: Optional[str]) -> List[str]:
    if not value:
        return []
    return [token.strip() for token in value.split(',') if token.strip()]


def _dedupe_clients(names: List[str]) -> List[str]:
    deduped: List[str] = []
    seen = set()
    for name in names:
        if name in seen:
            continue
        seen.add(name)
        deduped.append(name)
    return deduped


# ============================================================================
# Module State
# ============================================================================

AI_MCP_CONFIG_ENV = 'DI_EFFECT_AI_MCP_CONFIG'
AGENTIC_MCP_CONFIG_ENV = 'DI_EFFECT_AGENTIC_MCP_CONFIG'
JUNIE_MCP_CONFIG_ENV = 'DI_EFFECT_JUNIE_MCP_CONFIG'
_CLIENT_SPECS: Tuple[_ClientSpec, ...] = (
    _ClientSpec(
        key='agentic',
        label='Agentic tools',
        target_name='repo-local',
        default_env=AGENTIC_MCP_CONFIG_ENV,
        default_parts=('.config', 'agentic', 'mcp.json'),
        repo_local_parts=('var', 'tools', 'mcp', 'agentic', 'mcp.json'),
        smoke_enabled=False,
    ),
    _ClientSpec(
        key='ai',
        label='AI Assistant',
        target_name='repo-local-ai',
        default_env=AI_MCP_CONFIG_ENV,
        default_parts=('.ai', 'mcp', 'mcp.json'),
        repo_local_parts=('.ai', 'mcp', 'mcp.json'),
        smoke_enabled=True,
    ),
    _ClientSpec(
        key='junie',
        label='Junie',
        target_name='repo-local-junie',
        default_env=JUNIE_MCP_CONFIG_ENV,
        default_parts=('.junie', 'mcp', 'mcp.json'),
        repo_local_parts=('.junie', 'mcp', 'mcp.json'),
        smoke_enabled=True,
    ),
)
