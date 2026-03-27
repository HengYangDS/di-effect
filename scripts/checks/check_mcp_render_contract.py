"""Validate rendered MCP config contracts for core profiles."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast

import di_effect_tooling.mcp.cli as mcp_cli
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.mcp.runtime.assembly import McpAssembly
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.mcp.runtime.catalog import load_mcp_catalog
from di_effect_tooling.mcp.runtime.config import merge_mcp_config
from di_effect_tooling.mcp.runtime.config import render_template_text
from di_effect_tooling.mcp.runtime.paths import normalize_slash_path
from di_effect_tooling.mcp.runtime.pkgdata_access import read_mcp_pkgdata_text
from di_effect_tooling.mcp.runtime.targets import LOCAL_CLIENT_TARGET
from di_effect_tooling.mcp.runtime.targets import apply_mcp_target_payload
from di_effect_tooling.mcp.runtime.templates import load_template_text
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_UNRESOLVED_VAR_PATTERN = re.compile(r'\$\{([A-Za-z_][A-Za-z0-9_]*)\}')
_STRICT_RENDER_VARS = frozenset(
    (
        'REPO_ROOT',
        'MCP_PYTHON',
        'PATHSEP',
        'REPO_PYTHONPATH',
        'SKILLS_DIR',
        'MEMORY_DB_PATH',
        'DATABASE_URL',
        'REDIS_URL',
        'DI_EFFECT_IT_MYSQL_CONNECTION_STRING',
        'DI_EFFECT_IT_MYSQL_USER',
        'DI_EFFECT_IT_MYSQL_PASSWORD',
        'DI_EFFECT_IT_MSSQL_SERVER_NAME',
        'DI_EFFECT_IT_MSSQL_DATABASE_NAME',
        'DI_EFFECT_IT_MSSQL_SQL_AUTH_MODE',
        'DI_EFFECT_IT_MSSQL_USERNAME',
        'DI_EFFECT_IT_MSSQL_PASSWORD',
        'DI_EFFECT_IT_DUCKDB_PATH',
    )
)

# ============================================================================
# Helpers
# ============================================================================


def _render_profile_payload(
    root: Path,
    profile: str,
    *,
    assembly: Optional[McpAssembly] = None,
) -> Dict[str, object]:
    """Return merged rendered MCP payload for a shared profile."""
    root_str = str(root)
    template = render_template_text(load_template_text(), root_str, sys.executable)
    shared = _render_profile_overlay(root, profile, assembly=assembly)
    merged: Dict[str, object] = {}
    if shared:
        merged = merge_mcp_config(merged, shared, overwrite=False)
    return merge_mcp_config(merged, template, overwrite=True)


def _render_profile_overlay(
    root: Path,
    profile: str,
    *,
    assembly: Optional[McpAssembly] = None,
) -> Optional[Dict[str, object]]:
    """Return rendered shared overlay payload for one MCP profile."""
    return mcp_cli._resolve_shared_overlay(  # noqa: SLF001
        str(root),
        sys.executable,
        shared_config=None,
        skip_shared=False,
        profile=profile,
        assembly=assembly,
    )


def _render_component_payload(root: Path, resource_name: str) -> Dict[str, object]:
    """Return rendered payload for one catalog component resource."""
    text = (
        read_mcp_pkgdata_text(
            resource_name,
            required=True,
            missing_prefix='Missing MCP template resource',
        )
        or ''
    )
    return render_template_text(text, str(root), sys.executable)


def _collect_unresolved_vars(payload: object, *, path: str = '$') -> List[Tuple[str, str]]:
    """Collect unresolved ``${...}`` placeholders from nested payload values."""
    if isinstance(payload, dict):
        unresolved: List[Tuple[str, str]] = []
        for key, value in payload.items():
            unresolved.extend(_collect_unresolved_vars(value, path=f'{path}.{key}'))
        return unresolved
    if isinstance(payload, list):
        unresolved_list: List[Tuple[str, str]] = []
        for index, value in enumerate(payload):
            unresolved_list.extend(_collect_unresolved_vars(value, path=f'{path}[{index}]'))
        return unresolved_list
    if isinstance(payload, str):
        names = sorted(set(_UNRESOLVED_VAR_PATTERN.findall(payload)))
        return [(path, name) for name in names]
    return []


def _validate_memory_db_path(payload: Dict[str, object], root: Path) -> List[str]:
    """Validate memory-local DB location when path points inside the repository."""
    issues: List[str] = []
    servers = payload.get('mcpServers')
    if not isinstance(servers, dict):
        return ['Rendered MCP config must define object field "mcpServers".']
    memory_local = servers.get('memory-local')
    if not isinstance(memory_local, dict):
        return issues
    env = memory_local.get('env')
    if not isinstance(env, dict):
        return ['mcpServers.memory-local.env must be an object.']
    raw_path = env.get('MEMORY_DB_PATH')
    if not isinstance(raw_path, str) or not raw_path.strip():
        return ['mcpServers.memory-local.env.MEMORY_DB_PATH must be a non-empty string.']
    if _UNRESOLVED_VAR_PATTERN.search(raw_path):
        return ['mcpServers.memory-local.env.MEMORY_DB_PATH must not contain unresolved ${...}.']
    normalized_path = normalize_slash_path(raw_path)
    root_path = normalize_slash_path(str(root))
    safe_prefix = root_path + '/var/tools/mcp/memory/'
    repo_prefix = root_path + '/'
    if normalized_path.startswith(repo_prefix) and not normalized_path.startswith(safe_prefix):
        issues.append(
            'mcpServers.memory-local.env.MEMORY_DB_PATH must live under '
            'var/tools/mcp/memory/ when pointing inside repo root.'
        )
    return issues


def _validate_payload(payload: Dict[str, object], root: Path) -> List[str]:
    """Validate rendered payload structure and unresolved placeholders."""
    issues: List[str] = []
    unresolved = _collect_unresolved_vars(payload)
    for value_path, name in unresolved:
        if name not in _STRICT_RENDER_VARS:
            continue
        issues.append(f'Unresolved placeholder: {value_path} -> ${{{name}}}')
    issues.extend(_validate_memory_db_path(payload, root))
    servers = payload.get('mcpServers')
    if not isinstance(servers, dict):
        return issues
    if not servers:
        issues.append('Rendered MCP config contains no MCP servers.')
        return issues
    for name, raw_server in sorted(servers.items()):
        if not isinstance(raw_server, dict):
            issues.append(f'mcpServers.{name} must be an object.')
            continue
        has_command = isinstance(raw_server.get('command'), str) and bool(
            str(raw_server.get('command')).strip()
        )
        has_url = isinstance(raw_server.get('url'), str) and bool(
            str(raw_server.get('url')).strip()
        )
        if not has_command and not has_url:
            issues.append(f'mcpServers.{name} must define a non-empty "command" or "url".')
    return issues


def _validate_component_server_contract(
    component_name: str,
    expected_servers: Tuple[str, ...],
    payload: Dict[str, object],
) -> List[str]:
    """Validate that one rendered component payload matches catalog-declared source servers."""
    servers = payload.get('mcpServers')
    if not isinstance(servers, dict):
        return [
            f'[{component_name}] rendered component payload must define object field "mcpServers".'
        ]
    actual = tuple(sorted(str(name).strip().lower() for name in servers if str(name).strip()))
    expected = tuple(sorted(server.lower() for server in expected_servers))
    if actual == expected:
        return []
    return [
        '[{0}] catalog/rendered server drift: expected {1}, got {2}'.format(
            component_name,
            list(expected),
            list(actual),
        )
    ]


def _validate_profile_export_contract(
    profile: str,
    expected_exports: Tuple[str, ...],
    payload: Optional[Dict[str, object]],
) -> List[str]:
    """Validate that rendered shared overlay exports match assembly-declared exports."""
    if not isinstance(payload, dict):
        return [f'[{profile}] rendered shared overlay payload must not be empty']
    servers = payload.get('mcpServers')
    if not isinstance(servers, dict):
        return [
            f'[{profile}] rendered shared overlay payload must define object field "mcpServers".'
        ]
    actual = tuple(sorted(str(name).strip().lower() for name in servers if str(name).strip()))
    expected = tuple(sorted(server.lower() for server in expected_exports))
    if actual == expected:
        return []
    return [
        '[{0}] assembly/rendered export drift: expected {1}, got {2}'.format(
            profile,
            list(expected),
            list(actual),
        )
    ]


def _validate_local_client_payload_contract(
    profile: str,
    original_payload: Dict[str, object],
    adapted_payload: Dict[str, object],
) -> List[str]:
    """Validate tracked local-client target behavior against one rendered profile payload."""
    issues: List[str] = []
    original_servers = original_payload.get('mcpServers')
    adapted_servers = adapted_payload.get('mcpServers')
    if not isinstance(original_servers, dict) or not isinstance(adapted_servers, dict):
        return [f'[{profile}] adapted local-client payload must define object field "mcpServers".']
    if 'desktop-commander' in adapted_servers:
        issues.append(f'[{profile}] local-client target must remove desktop-commander')
    original_memory = original_servers.get('memory')
    adapted_memory = adapted_servers.get('memory')
    if _uses_semantic_memory(original_memory):
        if adapted_memory == original_memory:
            issues.append(f'[{profile}] local-client target must replace semantic memory')
        if _uses_semantic_memory(adapted_memory):
            issues.append(f'[{profile}] local-client target still exposes semantic memory')
        if isinstance(adapted_memory, dict) and 'env' in adapted_memory:
            issues.append(f'[{profile}] local-client target must remove memory env override state')
    return issues


def _uses_semantic_memory(server: object) -> bool:
    """Return whether a server payload still points at semantic memory."""
    if not isinstance(server, dict):
        return False
    args = server.get('args')
    if not isinstance(args, list):
        return False
    return any(isinstance(item, str) and 'mcp-ai-memory@' in item for item in args)


def _check_profiles(root: Path, assembly: McpAssembly, profiles: List[str]) -> List[str]:
    """Check rendered contracts for all selected profiles."""
    issues: List[str] = []
    for profile in profiles:
        overlay = _render_profile_overlay(root, profile, assembly=assembly)
        issues.extend(
            _validate_profile_export_contract(
                profile,
                tuple(
                    cast(str, export['export_name']) for export in assembly.profile_exports(profile)
                ),
                overlay,
            )
        )
        payload = _render_profile_payload(root, profile, assembly=assembly)
        profile_issues = _validate_payload(payload, root)
        for issue in profile_issues:
            issues.append(f'[{profile}] {issue}')
    return issues


def _check_catalog_contract(root: Path) -> List[str]:
    """Check catalog declarations against rendered component payloads."""
    catalog = load_mcp_catalog(root=root)
    issues: List[str] = []
    for component_name, component in sorted(catalog.components.items()):
        resource_name = str(component['resource'])
        payload = _render_component_payload(root, resource_name)
        issues.extend(
            _validate_component_server_contract(
                component_name,
                tuple(
                    sorted(
                        {
                            cast(str, export['source_server'])
                            for export in cast(Tuple[Dict[str, object], ...], component['exports'])
                        }
                    )
                ),
                payload,
            )
        )
    return issues


def _check_local_client_target_contract(root: Path, profiles: List[str]) -> List[str]:
    """Check local-client target rules against rendered shared profiles."""
    issues: List[str] = []
    for profile in profiles:
        original_payload = _render_profile_payload(root, profile)
        adapted = apply_mcp_target_payload(
            original_payload,
            target=LOCAL_CLIENT_TARGET,
            root=root,
        )
        if not isinstance(adapted, dict):
            issues.append(f'[{profile}] local-client target adaptation returned no payload')
            continue
        issues.extend(_validate_payload(adapted, root))
        issues.extend(_validate_local_client_payload_contract(profile, original_payload, adapted))
    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    assembly = load_mcp_assembly(root=root)
    issues = _check_catalog_contract(root)
    issues.extend(_check_profiles(root, assembly, list(assembly.contract_profiles)))
    issues.extend(_check_local_client_target_contract(root, list(assembly.contract_profiles)))
    if issues:
        emit_line('MCP render contract check failed:')
        for issue in issues:
            emit_line(f'- {issue}')
        return 1
    emit_line('MCP render contract check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
