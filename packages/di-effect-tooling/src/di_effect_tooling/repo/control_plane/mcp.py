"""Canonical control-plane MCP projection semantics.

Responsibility: project repo-local MCP inspection payloads into convergence-ready state,
MCP server runtime state, remediation commands, and warnings.
Usage: import from CLI or tooling read models that need MCP convergence facts.
Boundary: pure projection from already-collected inspection/runtime mappings; collection stays
with the caller.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Mapping
from typing import Sequence

from di_effect_core.normalize.projection.execution import project_mapping
from di_effect_core.normalize.projection.mapping import mapping_list
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.projection.model import projection_field
from di_effect_core.normalize.projection.model import projection_fields
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.mcp.runtime.configuration.projections.local_clients import (
    authoritative_repo_local_profile,
)
from di_effect_tooling.process.commands.rendering import format_command
from di_effect_tooling.repo.control_plane.checkout import same_worktree_root
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_LOCAL_CLIENT_STATE_FIELDS = (
    projection_field(
        'bound',
        lambda source: text_token(source.get('path')),
        normalizer=bool,
        default='',
    ),
    *projection_fields(
        ('path', 'relative_path', 'provenance_path'),
        normalizer=text_token,
        default='',
    ),
    projection_field(
        'provenance',
        normalizer=lambda value: dict(value or {}) if isinstance(value, Mapping) else {},
        default={},
    ),
    projection_field('exists', normalizer=bool, default=False),
    projection_field('status', normalizer=text_token, default=''),
    projection_field(
        'current',
        lambda source: text_token(source.get('status')) == 'current',
        normalizer=bool,
        default=False,
    ),
    projection_field(
        'drifted',
        lambda source: text_token(source.get('status')) == 'drifted',
        normalizer=bool,
        default=False,
    ),
)
_MCP_RUNTIME_SERVER_FIELDS = (
    projection_field('server_name', normalizer=text_token, default=''),
    projection_field('pid', normalizer=int_token, default=0),
    *projection_fields(
        ('pid_alive', 'process_alive', 'process_identity_matches'),
        normalizer=bool,
        default=False,
    ),
    *projection_fields(
        (
            'process_start_marker',
            'current_process_start_marker',
            'status',
            'event',
            'updated_at_utc',
            'repo_root',
            'boot_head_sha',
            'current_head_sha',
        ),
        normalizer=text_token,
        default='',
    ),
    *projection_fields(
        ('shares_checkout_with_current', 'stale'),
        normalizer=bool,
        default=False,
    ),
)

# ============================================================================
# Public API
# ============================================================================


def project_repo_local_mcp_payload(
    inspection: Mapping[str, Any],
    *,
    expected_profile: str,
) -> Dict[str, Any]:
    """Project one repo-local MCP inspection into canonical convergence payload fields."""
    target_map = {}
    for item in mapping_list(inspection.get('targets')):
        client = text_token(item.get('client'))
        if client:
            target_map[client] = item
    present_clients = text_tokens(inspection.get('present_clients'), split_commas=True)
    current_clients = text_tokens(inspection.get('current_clients'), split_commas=True)
    drifted_clients = text_tokens(inspection.get('drifted_clients'), split_commas=True)
    missing_clients = text_tokens(inspection.get('missing_clients'), split_commas=True)
    unverified_clients = text_tokens(inspection.get('unverified_clients'), split_commas=True)
    profile = text_token(inspection.get('profile') or expected_profile)
    remediation = _repo_local_mcp_remediation(
        missing_clients=missing_clients,
        drifted_clients=drifted_clients,
        profile=profile,
        targets_by_client={
            client: text_token(record.get('relative_path')) for client, record in target_map.items()
        },
    )
    client_states = {
        client: _repo_local_client_state(record) for client, record in target_map.items()
    }
    return {
        'agentic': client_states.get('agentic', _repo_local_client_state({})),
        'ai': client_states.get('ai', _repo_local_client_state({})),
        'junie': client_states.get('junie', _repo_local_client_state({})),
        'clients': client_states,
        'status': text_token(inspection.get('status')) or 'current',
        'repair_required': bool(inspection.get('repair_required')),
        'expected_profile': profile,
        'verification_available': bool(inspection.get('verification_available')),
        'verification_error': text_token(inspection.get('verification_error')),
        'present_clients': present_clients,
        'current_clients': current_clients,
        'drifted_clients': drifted_clients,
        'missing_clients': missing_clients,
        'unverified_clients': unverified_clients,
        'repair_targets': list(inspection.get('repair_targets') or []),
        'repair_commands': [
            str(item.get('command') or '').strip()
            for item in remediation
            if str(item.get('kind') or '').strip() == 'sync-repo-local-mcp'
            and str(item.get('command') or '').strip()
        ],
        'check_commands': [
            str(item.get('command') or '').strip()
            for item in remediation
            if str(item.get('kind') or '').strip() == 'check-repo-local-mcp'
            and str(item.get('command') or '').strip()
        ],
        'remediation': remediation,
    }


def repo_local_mcp_warnings(payload: Mapping[str, Any]) -> List[str]:
    """Return canonical warning messages for one repo-local MCP convergence payload."""
    missing_clients = text_tokens(payload.get('missing_clients'), split_commas=True)
    drifted_clients = text_tokens(payload.get('drifted_clients'), split_commas=True)
    verification_error = text_token(payload.get('verification_error'))
    warnings = []
    if missing_clients:
        warnings.append(
            'Repo-local MCP config missing for {}; local agentic clients may miss current worktree truth.'.format(
                ', '.join(missing_clients)
            )
        )
    if drifted_clients:
        warnings.append(
            'Repo-local MCP config drifted for {}; local agentic clients may miss current worktree truth.'.format(
                ', '.join(drifted_clients)
            )
        )
    if verification_error:
        warnings.append(f'Repo-local MCP config verification unavailable: {verification_error}')
    return warnings


def project_mcp_runtime_payload(
    records: Sequence[Mapping[str, Any]],
    *,
    current_checkout: Mapping[str, Any],
) -> Dict[str, Any]:
    """Project collected MCP server runtime records into convergence-ready state."""
    current_head = text_token(current_checkout.get('checkout_head_sha'))
    current_root = text_token(current_checkout.get('checkout_root'))
    servers = []
    warnings = []
    stale_count = 0
    for record in records:
        boot = record.get('boot')
        boot = boot if isinstance(boot, Mapping) else {}
        pid = int_token(record.get('pid'))
        pid_alive = bool(record.get('pid_alive'))
        runtime_name = text_token(record.get('runtime_name'))
        server_name = text_token(
            record.get('server_name') or boot.get('server_name') or runtime_name
        )
        recorded_start_marker = text_token(record.get('process_start_marker'))
        current_start_marker = text_token(record.get('current_process_start_marker'))
        process_identity_matches = bool(
            not recorded_start_marker
            or (current_start_marker and current_start_marker == recorded_start_marker)
        )
        process_alive = bool(pid_alive and process_identity_matches)
        if pid_alive and recorded_start_marker and not process_identity_matches:
            warnings.append(
                f'MCP server {server_name} runtime pid {pid} no longer matches its recorded process identity; '
                'ignoring stale runtime state.'
            )
        boot_head = text_token(boot.get('head_sha'))
        boot_root = text_token(boot.get('repo_root') or record.get('repo_root'))
        shares_checkout = same_worktree_root(boot_root, current_root)
        stale = bool(
            process_alive
            and shares_checkout
            and current_head
            and boot_head
            and boot_head != current_head
        )
        if stale:
            stale_count += 1
            warnings.append(
                f'MCP server {server_name} booted at HEAD {boot_head}, but current checkout HEAD is {current_head}.'
            )
        raw_status = text_token(record.get('status')) or 'active'
        status = 'stale' if stale else raw_status
        if not process_alive and raw_status == 'active':
            status = 'inactive'
        servers.append(
            project_mapping(
                {
                    'server_name': server_name,
                    'pid': pid,
                    'pid_alive': pid_alive,
                    'process_alive': process_alive,
                    'process_identity_matches': process_identity_matches,
                    'process_start_marker': recorded_start_marker,
                    'current_process_start_marker': current_start_marker,
                    'status': status,
                    'event': record.get('event'),
                    'updated_at_utc': record.get('updated_at_utc'),
                    'repo_root': boot_root,
                    'boot_head_sha': boot_head,
                    'current_head_sha': current_head if shares_checkout else '',
                    'shares_checkout_with_current': shares_checkout,
                    'stale': stale,
                },
                _MCP_RUNTIME_SERVER_FIELDS,
            )
        )
    return {
        'tracked_servers': len(servers),
        'stale_servers': stale_count,
        'servers': servers,
        'warnings': text_tokens(warnings),
    }


def repo_local_mcp_projection_command(
    *,
    targets: Sequence[str],
    check: bool,
    profile: str,
    ensure_venv: bool = False,
) -> str:
    """Return the public command that syncs or checks repo-local MCP targets."""
    parts = build_required_command_plane_tool_command('workspace.mcp.sync-local-clients')
    if check:
        parts.append('--check')
    if ensure_venv:
        parts.append('--ensure-venv')
    resolved_profile = text_token(profile)
    if resolved_profile and resolved_profile != authoritative_repo_local_profile():
        parts.extend(['--profile', resolved_profile])
    for target in targets:
        token = text_token(target)
        if token:
            parts.extend(['--target', token])
    return format_command(parts)


# ============================================================================
# Private Helpers
# ============================================================================


def _repo_local_client_state(payload: object) -> Dict[str, Any]:
    return project_mapping(mapping_payload(payload), _REPO_LOCAL_CLIENT_STATE_FIELDS)


def _repo_local_mcp_remediation(
    *,
    missing_clients: Sequence[str],
    drifted_clients: Sequence[str],
    profile: str,
    targets_by_client: Mapping[str, str],
) -> List[Dict[str, Any]]:
    clients = text_tokens(
        list(missing_clients) + list(drifted_clients),
        split_commas=True,
    )
    if not clients:
        return []
    targets = _repo_local_mcp_target_paths(clients, targets_by_client=targets_by_client)
    sync_command = repo_local_mcp_projection_command(
        targets=targets,
        check=False,
        profile=profile,
        ensure_venv=True,
    )
    check_command = repo_local_mcp_projection_command(
        targets=targets,
        check=True,
        profile=profile,
    )
    return [
        {
            'kind': 'sync-repo-local-mcp',
            'severity': 'action',
            'clients': clients,
            'targets': targets,
            'message': _repo_local_mcp_sync_message(
                missing_clients=missing_clients,
                drifted_clients=drifted_clients,
            ),
            'command': sync_command,
        },
        {
            'kind': 'check-repo-local-mcp',
            'severity': 'notice',
            'clients': clients,
            'targets': targets,
            'message': 'Verify the repo-local MCP configs are current for this checkout.',
            'command': check_command,
        },
    ]


def _repo_local_mcp_target_paths(
    clients: Sequence[str],
    *,
    targets_by_client: Mapping[str, str],
) -> List[str]:
    targets: List[str] = []
    for client in text_tokens(clients, split_commas=True):
        target = text_token(targets_by_client.get(client))
        if target:
            targets.append(target)
    return targets


def _repo_local_mcp_sync_message(
    *,
    missing_clients: Sequence[str],
    drifted_clients: Sequence[str],
) -> str:
    missing = text_tokens(missing_clients, split_commas=True)
    drifted = text_tokens(drifted_clients, split_commas=True)
    if drifted and not missing:
        return (
            'Rewrite repo-local MCP configs for the drifted local agentic clients before relying on '
            'cross-worktree coordination.'
        )
    if missing and drifted:
        return (
            'Write repo-local MCP configs for the missing or drifted local agentic clients before relying '
            'on cross-worktree coordination.'
        )
    return (
        'Write repo-local MCP configs for the missing local agentic clients before relying on '
        'cross-worktree coordination.'
    )
