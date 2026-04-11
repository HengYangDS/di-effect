"""Validate rendered MCP config contracts for core profiles."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from copy import deepcopy
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.mcp.runtime.assembly import McpAssembly
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.mcp.runtime.catalog import load_mcp_catalog
from di_effect_tooling.mcp.runtime.config import merge_mcp_config
from di_effect_tooling.mcp.runtime.config import render_template_text
from di_effect_tooling.mcp.runtime.materialization import materialize_catalog_component_payload
from di_effect_tooling.mcp.runtime.pkgdata_access import read_mcp_pkgdata_text
from di_effect_tooling.mcp.runtime.targets import LOCAL_CLIENT_TARGET
from di_effect_tooling.mcp.runtime.targets import McpTargetRules
from di_effect_tooling.mcp.runtime.targets import apply_mcp_target_payload
from di_effect_tooling.mcp.runtime.targets import load_mcp_target_rules
from di_effect_tooling.mcp.runtime.template_contract import MCP_TEMPLATE_STRICT_RENDER_KEYS
from di_effect_tooling.mcp.runtime.template_contract import collect_memory_db_path_hygiene_issues
from di_effect_tooling.mcp.runtime.template_contract import collect_unresolved_template_vars
from di_effect_tooling.mcp.runtime.templates import load_template_text
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


class _RenderContractContext(object):
    """Local render context with reusable cached MCP payloads."""

    __slots__ = (
        'assembly',
        'base_template_payload',
        'component_payloads',
        'component_source_payloads',
        'mcp_python',
        'profile_overlays',
        'profile_payloads',
        'root',
        'root_str',
        'target_rules',
    )

    def __init__(
        self,
        *,
        root: Path,
        assembly: McpAssembly,
        target_rules: McpTargetRules,
        mcp_python: str,
    ) -> None:
        self.assembly = assembly
        self.base_template_payload = None  # type: Optional[Dict[str, object]]
        self.component_payloads = {}  # type: Dict[str, Dict[str, object]]
        self.component_source_payloads = {}  # type: Dict[str, Dict[str, object]]
        self.mcp_python = mcp_python
        self.profile_overlays = {}  # type: Dict[str, Optional[Dict[str, object]]]
        self.profile_payloads = {}  # type: Dict[str, Dict[str, object]]
        self.root = root
        self.root_str = str(root)
        self.target_rules = target_rules


def _build_render_context(
    root: Path,
    *,
    assembly: Optional[McpAssembly] = None,
    target_rules: Optional[McpTargetRules] = None,
    mcp_python: Optional[str] = None,
) -> _RenderContractContext:
    """Build one reusable render context for the contract check."""
    resolved_assembly = assembly or load_mcp_assembly(root=root)
    resolved_rules = target_rules or load_mcp_target_rules(root=root)
    resolved_python = mcp_python or sys.executable
    return _RenderContractContext(
        root=root,
        assembly=resolved_assembly,
        target_rules=resolved_rules,
        mcp_python=resolved_python,
    )


def _render_base_template_payload(context: _RenderContractContext) -> Dict[str, object]:
    """Return cached rendered base template payload."""
    if context.base_template_payload is None:
        context.base_template_payload = render_template_text(
            load_template_text(),
            context.root_str,
            context.mcp_python,
        )
    return context.base_template_payload


def _render_component_payload(
    context: _RenderContractContext,
    resource_name: str,
) -> Dict[str, object]:
    """Return cached rendered payload for one catalog component resource."""
    payload = context.component_payloads.get(resource_name)
    if payload is not None:
        return payload
    text = (
        read_mcp_pkgdata_text(
            resource_name,
            required=True,
            missing_prefix='Missing MCP template resource',
        )
        or ''
    )
    payload = render_template_text(text, context.root_str, context.mcp_python)
    context.component_payloads[resource_name] = payload
    return payload


def _load_component_source_payload(
    context: _RenderContractContext,
    resource_name: str,
) -> Dict[str, object]:
    """Return cached raw pkgdata payload for one catalog component resource."""
    payload = context.component_source_payloads.get(resource_name)
    if payload is not None:
        return payload
    text = (
        read_mcp_pkgdata_text(
            resource_name,
            required=True,
            missing_prefix='Missing MCP template resource',
        )
        or ''
    )
    loaded = json.loads(text)
    if not isinstance(loaded, dict):
        message = 'MCP component resource "{0}" must contain a JSON object payload.'.format(
            resource_name
        )
        raise TypeError(message)
    payload = cast(Dict[str, object], loaded)
    context.component_source_payloads[resource_name] = payload
    return payload


def _render_profile_overlay(
    context: _RenderContractContext,
    profile: str,
) -> Optional[Dict[str, object]]:
    """Return cached rendered shared overlay payload for one MCP profile."""
    if profile in context.profile_overlays:
        return context.profile_overlays[profile]
    merged: Dict[str, object] = {'mcpServers': {}}
    merged_servers = cast(Dict[str, object], merged['mcpServers'])
    for export in context.assembly.profile_exports(profile):
        resource_name = cast(str, export['resource'])
        source_server = cast(str, export['source_server'])
        export_name = cast(str, export['export_name'])
        segment_overlay = _render_component_payload(context, resource_name)
        segment_servers = segment_overlay.get('mcpServers')
        if not isinstance(segment_servers, dict):
            message = 'MCP component resource "{0}" must define object field "mcpServers".'.format(
                resource_name
            )
            raise TypeError(message)
        if source_server not in segment_servers:
            message = 'MCP component resource "{0}" does not define source server "{1}"'.format(
                resource_name,
                source_server,
            )
            raise SystemExit(message)
        merged_servers[export_name] = deepcopy(segment_servers[source_server])
    overlay = merged if merged_servers else None
    context.profile_overlays[profile] = overlay
    return overlay


def _render_profile_payload(
    context: _RenderContractContext,
    profile: str,
) -> Dict[str, object]:
    """Return cached merged rendered MCP payload for a shared profile."""
    payload = context.profile_payloads.get(profile)
    if payload is not None:
        return payload
    template = _render_base_template_payload(context)
    shared = _render_profile_overlay(context, profile)
    merged: Dict[str, object] = {}
    if shared:
        merged = merge_mcp_config(merged, shared, overwrite=False)
    payload = merge_mcp_config(merged, template, overwrite=True)
    context.profile_payloads[profile] = payload
    return payload


def _collect_unresolved_vars(payload: object, *, path: str = '$') -> List[Tuple[str, str]]:
    """Collect unresolved ``${...}`` placeholders from nested payload values."""
    return collect_unresolved_template_vars(payload, path=path)


def _validate_memory_db_path(payload: Dict[str, object], root: Path) -> List[str]:
    """Validate MCP memory storage location when path points inside the repository."""
    return collect_memory_db_path_hygiene_issues(payload, root=root)


def _validate_payload(payload: Dict[str, object], root: Path) -> List[str]:
    """Validate rendered payload structure and unresolved placeholders."""
    issues: List[str] = []
    unresolved = _collect_unresolved_vars(payload)
    for value_path, name in unresolved:
        if name not in MCP_TEMPLATE_STRICT_RENDER_KEYS:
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


def _validate_component_materialization_contract(
    component_name: str,
    resource_name: str,
    expected_payload: Dict[str, object],
    actual_payload: Dict[str, object],
) -> List[str]:
    """Validate that tracked pkgdata matches catalog-derived materialization."""
    if actual_payload == expected_payload:
        return []
    return [
        '[{0}] pkgdata materialization drift for "{1}"; run scripts/sync/sync_mcp_pkgdata.py'.format(
            component_name,
            resource_name,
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
    for name, raw_server in sorted(adapted_servers.items()):
        if isinstance(raw_server, dict) and '_meta' in raw_server:
            issues.append(f'[{profile}] local-client target must strip server _meta from {name}')
    if _normalize_server_without_meta(
        original_servers.get('desktop-commander')
    ) != _normalize_server_without_meta(adapted_servers.get('desktop-commander')):
        issues.append(f'[{profile}] local-client target must preserve desktop-commander')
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


def _normalize_server_without_meta(server: object) -> object:
    """Return a server payload with local-client-incompatible metadata removed."""
    if not isinstance(server, dict):
        return server
    payload = dict(server)
    payload.pop('_meta', None)
    return payload


def _check_profiles(context: _RenderContractContext, profiles: List[str]) -> List[str]:
    """Check rendered contracts for all selected profiles."""
    issues: List[str] = []
    for profile in profiles:
        overlay = _render_profile_overlay(context, profile)
        issues.extend(
            _validate_profile_export_contract(
                profile,
                tuple(
                    cast(str, export['export_name'])
                    for export in context.assembly.profile_exports(profile)
                ),
                overlay,
            )
        )
        payload = _render_profile_payload(context, profile)
        profile_issues = _validate_payload(payload, context.root)
        for issue in profile_issues:
            issues.append(f'[{profile}] {issue}')
    return issues


def _check_catalog_contract(context: _RenderContractContext) -> List[str]:
    """Check catalog declarations against rendered component payloads."""
    catalog = load_mcp_catalog(root=context.root)
    issues: List[str] = []
    for component_name, component in sorted(catalog.components.items()):
        resource_name = str(component['resource'])
        source_payload = _load_component_source_payload(context, resource_name)
        expected_payload = materialize_catalog_component_payload(
            component_name,
            component,
            servers=catalog.servers,
        )
        issues.extend(
            _validate_component_materialization_contract(
                component_name,
                resource_name,
                expected_payload,
                source_payload,
            )
        )
        payload = _render_component_payload(context, resource_name)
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


def _check_local_client_target_contract(
    context: _RenderContractContext,
    profiles: List[str],
) -> List[str]:
    """Check local-client target rules against rendered shared profiles."""
    issues: List[str] = []
    for profile in profiles:
        original_payload = _render_profile_payload(context, profile)
        adapted = apply_mcp_target_payload(
            original_payload,
            target=LOCAL_CLIENT_TARGET,
            rules=context.target_rules,
        )
        if not isinstance(adapted, dict):
            issues.append(f'[{profile}] local-client target adaptation returned no payload')
            continue
        issues.extend(_validate_payload(adapted, context.root))
        issues.extend(_validate_local_client_payload_contract(profile, original_payload, adapted))
    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    context = _build_render_context(root)
    contract_profiles = list(context.assembly.contract_profiles)
    issues = _check_catalog_contract(context)
    issues.extend(_check_profiles(context, contract_profiles))
    issues.extend(_check_local_client_target_contract(context, contract_profiles))
    if issues:
        emit_check_failure_report(
            'MCP Render Contract',
            rows=[('Profiles', len(contract_profiles))],
            issues=issues,
        )
        return 1
    emit_check_success(
        'MCP render contract',
        detail='validated {0} contract profile(s)'.format(len(contract_profiles)),
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
