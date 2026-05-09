"""Repo-local MCP payload rendering and normalization.

Responsibility: render shared MCP payloads and normalize repo-local path/env values.
Usage: import from repo-local MCP projection flows.
Boundary: payload construction only; target discovery and file writing stay with callers.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
from copy import deepcopy
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_mapping
from di_effect_tooling.mcp.runtime.assembly.graph import McpAssembly
from di_effect_tooling.mcp.runtime.assembly.load import load_mcp_assembly
from di_effect_tooling.mcp.runtime.configuration.payload.host_commands import (
    normalize_mcp_payload_for_host,
)
from di_effect_tooling.mcp.runtime.configuration.payload.payloads import merge_mcp_config
from di_effect_tooling.mcp.runtime.configuration.payload.payloads import require_mcp_servers_map
from di_effect_tooling.mcp.runtime.configuration.payload.templates import (
    load_repo_example_template_env_values,
)
from di_effect_tooling.mcp.runtime.configuration.payload.templates import render_template
from di_effect_tooling.mcp.runtime.configuration.payload.templates import render_template_text
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.loading import load_mcp_runtime_spec
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.model import McpRuntimeSpec
from di_effect_tooling.mcp.runtime.configuration.target_rules import apply_mcp_target_payload
from di_effect_tooling.mcp.runtime.host.venv import resolve_mcp_python
from di_effect_tooling.mcp.runtime.templating.pkgdata_access import read_mcp_pkgdata_text
from di_effect_tooling.mcp.runtime.templating.template_contract import MCP_TEMPLATE_DIRECT_ENV_KEYS
from di_effect_tooling.mcp.runtime.templating.template_contract import (
    MCP_TEMPLATE_EXAMPLE_SAMPLE_VALUES,
)
from di_effect_tooling.mcp.runtime.templating.template_contract import (
    MCP_TEMPLATE_REPO_PATH_ENV_KEYS,
)
from di_effect_tooling.mcp.runtime.templating.template_contract import (
    collect_memory_db_path_hygiene_issues,
)
from di_effect_tooling.mcp.runtime.templating.template_contract import (
    collect_unresolved_template_vars,
)
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

SQLITE_URL_PREFIX = 'sqlite:///'
TRACKED_REPO_LOCAL_ENV_KEYS = frozenset(
    (*MCP_TEMPLATE_DIRECT_ENV_KEYS, *MCP_TEMPLATE_REPO_PATH_ENV_KEYS)
)
_WINDOWS_ABSOLUTE_PATH_RE = re.compile(r'^[A-Za-z]:[\\/]')
_MAX_TEMPLATE_ISSUES = 12

# ============================================================================
# Public API
# ============================================================================


def sanitize_local_payload(
    payload: Dict[str, object],
    *,
    target: Optional[str] = 'repo-local',
    root: Optional[Path] = None,
    runtime_spec: Optional[McpRuntimeSpec] = None,
) -> Dict[str, object]:
    """Apply repo-local safety overrides for one target-specific MCP payload."""
    working_payload = deepcopy(payload)
    sanitized = apply_mcp_target_payload(working_payload, target=target)
    if sanitized is None:
        sanitized = working_payload
    host_normalized = normalize_mcp_payload_for_host(sanitized, runtime_spec=runtime_spec)
    if host_normalized is not None:
        sanitized = host_normalized
    root_path = (root or repo_root()).resolve()
    sample_values = _build_repo_local_sample_values(root_path)
    return _normalize_tracked_repo_local_payload(
        sanitized,
        root=root_path,
        sample_values=sample_values,
    )


def render_local_payload(
    *,
    root: Path,
    python_cmd: str,
    mcp_python: Optional[str],
    ensure_venv_flag: bool,
    shared_config: Optional[str],
    skip_shared: bool,
    profile: str,
    runtime_spec: Optional[McpRuntimeSpec] = None,
) -> Dict[str, object]:
    """Render one repo-local MCP payload from the shared SSOT configuration."""
    merged = render_profile_payload(
        root=root,
        python_cmd=python_cmd,
        mcp_python=mcp_python,
        ensure_venv_flag=ensure_venv_flag,
        shared_config=shared_config,
        skip_shared=skip_shared,
        profile=profile,
        runtime_spec=runtime_spec,
    )
    _raise_unresolved_template_vars(merged, source='repo-local MCP payload')
    _raise_memory_path_hygiene_issues(merged, root=root, source='repo-local MCP payload')
    return merged


def render_profile_payload(
    *,
    root: Path,
    python_cmd: str,
    mcp_python: Optional[str],
    ensure_venv_flag: bool,
    shared_config: Optional[str],
    skip_shared: bool,
    profile: str,
    runtime_spec: Optional[McpRuntimeSpec] = None,
) -> Dict[str, object]:
    """Render one MCP profile payload from the runtime assembly and pkgdata templates."""
    assembly = load_mcp_assembly(root=root)
    effective_runtime_spec = runtime_spec or load_mcp_runtime_spec(root=root)
    resolved_python = resolve_mcp_python(
        str(root),
        mcp_python,
        python_cmd,
        ensure_venv_flag,
        spec=effective_runtime_spec,
    )
    merged = _render_mcp_pkgdata_payload(
        'mcp.json',
        root=root,
        mcp_python=resolved_python,
        required=True,
    )
    if not skip_shared:
        for overlay in _profile_overlay_payloads(
            assembly=assembly,
            root=root,
            mcp_python=resolved_python,
            profile=profile,
            shared_config=shared_config,
        ):
            merged = merge_mcp_config(merged, overlay, overwrite=False)
    return merged


def serialize_payload(payload: Dict[str, object]) -> str:
    """Serialize one rendered MCP payload into stable JSON text."""
    return dump_json_mapping(payload, indent=2) + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _build_repo_local_sample_values(root: Path) -> Dict[str, str]:
    values = dict(MCP_TEMPLATE_EXAMPLE_SAMPLE_VALUES)
    env_values = load_repo_example_template_env_values(root)
    for key, value in env_values.items():
        values[key] = _normalize_repo_local_example_value(value, root=root)
    return values


def _normalize_tracked_repo_local_payload(
    payload: Dict[str, object],
    *,
    root: Path,
    sample_values: Dict[str, str],
) -> Dict[str, object]:
    servers = mapping_or_empty(payload.get('mcpServers'))
    if not servers:
        return payload
    for name, raw_server in tuple(servers.items()):
        server = mapping_or_empty(raw_server)
        if not server:
            continue
        _normalize_repo_local_server_payload(server, root=root, sample_values=sample_values)
        servers[name] = server
    payload['mcpServers'] = servers
    return payload


def _normalize_repo_local_server_payload(
    server: Dict[str, object],
    *,
    root: Path,
    sample_values: Dict[str, str],
) -> None:
    command = server.get('command')
    if isinstance(command, str):
        server['command'] = _normalize_repo_local_path_token(command, root=root)

    args = server.get('args')
    if isinstance(args, list):
        server['args'] = [
            _normalize_repo_local_path_token(arg, root=root) if isinstance(arg, str) else arg
            for arg in args
        ]

    env = mapping_or_empty(server.get('env'))
    if not env:
        return
    for key, raw in tuple(env.items()):
        if not isinstance(raw, str):
            continue
        if key == 'PYTHONPATH':
            env[key] = _normalize_repo_local_pythonpath(raw, root=root)
            continue
        if key in TRACKED_REPO_LOCAL_ENV_KEYS:
            env[key] = sample_values.get(key, raw)
            continue
        env[key] = _normalize_repo_local_path_token(raw, root=root)
    server['env'] = env


def _normalize_repo_local_pythonpath(value: str, *, root: Path) -> str:
    parts, separator = _split_repo_local_path_list(value)
    if not parts:
        return value
    normalized_parts = [_normalize_repo_local_path_token(part, root=root) for part in parts]
    return separator.join(normalized_parts)


def _split_repo_local_path_list(value: str) -> Tuple[List[str], str]:
    raw = str(value or '')
    if not raw:
        return [], os.pathsep
    if ';' in raw:
        separator = ';'
        return [part for part in raw.split(separator) if part], separator
    if os.pathsep == ':' and _WINDOWS_ABSOLUTE_PATH_RE.match(raw.strip()):
        return [raw], ':'
    separator = os.pathsep
    if separator in raw:
        return [part for part in raw.split(separator) if part], separator
    return [raw], separator


def _normalize_repo_local_path_token(value: str, *, root: Path) -> str:
    raw = str(value or '').strip()
    if not raw:
        return raw
    if raw.startswith(SQLITE_URL_PREFIX):
        return SQLITE_URL_PREFIX + _normalize_repo_local_path_token(
            raw[len(SQLITE_URL_PREFIX) :],
            root=root,
        )
    relative = _repo_relative_from_absolute(raw, root=root)
    if relative is None:
        return raw.replace('\\', '/')
    return _render_repo_relative_path(relative)


def _normalize_repo_local_example_value(value: str, *, root: Path) -> str:
    return _normalize_repo_local_path_token(str(value), root=root)


def _repo_relative_from_absolute(value: str, *, root: Path) -> Optional[str]:
    normalized = str(value or '').strip().replace('\\', '/')
    root_text = str(root.resolve()).replace('\\', '/').rstrip('/')
    if not normalized or not root_text:
        return None
    normalized_key = normalized.lower()
    root_key = root_text.lower()
    if normalized_key == root_key:
        return ''
    prefix = root_text + '/'
    if normalized_key.startswith(prefix.lower()):
        return normalized[len(prefix) :]
    return None


def _render_repo_relative_path(relative: str) -> str:
    normalized = str(relative or '').strip().replace('\\', '/')
    while normalized.startswith('./'):
        normalized = normalized[2:]
    return normalized if normalized else '.'


def _profile_overlay_payloads(
    *,
    assembly: McpAssembly,
    root: Path,
    mcp_python: str,
    profile: str,
    shared_config: Optional[str],
) -> Tuple[Dict[str, object], ...]:
    if shared_config:
        return (
            render_template(
                resolve_repo_path(root, shared_config),
                str(root),
                mcp_python,
            ),
        )
    overlay = _render_profile_export_overlay(
        assembly=assembly,
        root=root,
        mcp_python=mcp_python,
        profile=profile,
    )
    return (overlay,) if require_mcp_servers_map(overlay, source='profile overlay') else ()


def _render_profile_export_overlay(
    *,
    assembly: McpAssembly,
    root: Path,
    mcp_python: str,
    profile: str,
) -> Dict[str, object]:
    merged: Dict[str, object] = {'mcpServers': {}}
    merged_servers = require_mcp_servers_map(merged, source='profile overlay')
    rendered_resources: Dict[str, Dict[str, object]] = {}
    for export in assembly.profile_exports(profile):
        row = mapping_or_empty(export)
        resource_name = str(row.get('resource') or '')
        source_server = str(row.get('source_server') or '')
        export_name = str(row.get('export_name') or '')
        if resource_name not in rendered_resources:
            rendered_resources[resource_name] = _render_mcp_pkgdata_payload(
                resource_name,
                root=root,
                mcp_python=mcp_python,
                required=True,
            )
        segment_servers = require_mcp_servers_map(
            rendered_resources[resource_name],
            source='profile component overlay',
        )
        if source_server not in segment_servers:
            message = f'MCP component resource "{resource_name}" does not define source server "{source_server}"'
            raise ValueError(message)
        merged_servers[export_name] = segment_servers[source_server]
    return merged


def _render_mcp_pkgdata_payload(
    name: str,
    *,
    root: Path,
    mcp_python: str,
    required: bool,
) -> Dict[str, object]:
    text = read_mcp_pkgdata_text(
        name,
        required=required,
        missing_prefix='Missing MCP pkgdata resource',
    )
    if text is None:
        return {}
    return render_template_text(text, str(root), mcp_python)


def _raise_unresolved_template_vars(payload: Dict[str, object], *, source: str) -> None:
    unresolved = collect_unresolved_template_vars(payload)
    if not unresolved:
        return
    details = ', '.join(f'{path}:{name}' for path, name in unresolved[:_MAX_TEMPLATE_ISSUES])
    suffix = (
        ''
        if len(unresolved) <= _MAX_TEMPLATE_ISSUES
        else f', ... +{len(unresolved) - _MAX_TEMPLATE_ISSUES} more'
    )
    raise ValueError(f'{source} contains unresolved template variables: {details}{suffix}')


def _raise_memory_path_hygiene_issues(
    payload: Dict[str, object],
    *,
    root: Path,
    source: str,
) -> None:
    issues = collect_memory_db_path_hygiene_issues(payload, root=root)
    if issues:
        raise ValueError(f'{source} has memory path hygiene issues: {"; ".join(issues)}')
