"""MCP server checkout convergence checks.

Responsibility: fingerprint server checkout state and block stale long-lived server requests.
Usage: server modules call these helpers during startup and tool preflight.
Boundary: checkout drift only; runtime-state persistence and CLI routing live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_tooling.git.commands.refs import git_head_branch
from di_effect_tooling.git.commands.refs import git_head_sha
from di_effect_tooling.mcp.runtime.configuration.projections.local_clients import (
    authoritative_repo_local_profile,
)
from di_effect_tooling.mcp.runtime.configuration.projections.local_clients import (
    inspect_repo_local_configs,
)
from di_effect_tooling.mcp.runtime.configuration.projections.local_clients import (
    sync_repo_local_configs,
)
from di_effect_tooling.mcp.servers.shared.model import RepoPaths
from di_effect_tooling.mcp.servers.shared.state import record_mcp_server_runtime_state

# ============================================================================
# Types and Constants
# ============================================================================

SERVER_CONVERGENCE_EXIT_CODE = 3

# ============================================================================
# Public API
# ============================================================================


def activate_server_checkout(repo_paths: RepoPaths, *, server_name: str) -> Dict[str, str]:
    """Converge repo-local MCP projection and return one server boot fingerprint."""
    _bootstrap_current_checkout_repo_local_mcp(repo_paths.root, server_name=server_name)
    boot = capture_server_checkout_state(repo_paths.root)
    record_mcp_server_runtime_state(
        repo_paths.root,
        server_name=server_name,
        event='server_started',
        boot_checkout=boot,
        current_checkout=boot,
    )
    return boot


def capture_server_checkout_state(root: Path) -> Dict[str, str]:
    """Return one lightweight checkout fingerprint for a running MCP server."""
    root_path = Path(root).resolve()
    return {
        'repo_root': root_path.as_posix(),
        'branch': str(git_head_branch(root_path) or '').strip(),
        'head_sha': str(git_head_sha(root_path) or '').strip(),
    }


def server_checkout_drift_payload(
    *,
    root: Path,
    boot_checkout: Mapping[str, object],
    action_label: str,
    server_name: str = '',
) -> Optional[Dict[str, object]]:
    """Return a fail-closed payload when a long-lived MCP server trails checkout HEAD."""
    boot = dict(boot_checkout) if isinstance(boot_checkout, dict) else {}
    if not boot:
        return None
    current = capture_server_checkout_state(Path(root))
    boot_head = str(boot.get('head_sha') or '').strip()
    current_head = str(current.get('head_sha') or '').strip()
    if not boot_head or not current_head or boot_head == current_head:
        return None
    action = str(action_label or '').strip() or 'MCP request'
    message = (
        'MCP server booted against HEAD {} ({}) but checkout is now {} ({}); '
        'refusing {} until the agentic client reconnects to the current checkout.'
    ).format(
        boot_head,
        str(boot.get('branch') or 'detached').strip() or 'detached',
        current_head,
        str(current.get('branch') or 'detached').strip() or 'detached',
        action,
    )
    payload: Dict[str, object] = {
        'ok': False,
        'exit_code': SERVER_CONVERGENCE_EXIT_CODE,
        'action': action,
        'status': 'blocked',
        'blocked': True,
        'message': message,
        'blocking_reasons': [message],
        'remediation': [_server_restart_remediation()],
        'server_convergence': {
            'boot': boot,
            'current': current,
        },
    }
    record_mcp_server_runtime_state(
        Path(root),
        server_name=str(server_name or boot.get('server_name') or 'mcp-server'),
        event='server_head_drift_blocked',
        boot_checkout=boot,
        current_checkout=current,
        status='stale',
        message=message,
    )
    return payload


def server_repo_paths_checkout_drift_payload(
    *,
    repo_paths: RepoPaths,
    boot_checkout: Mapping[str, object],
    action_label: str,
    server_name: str = '',
) -> Optional[Dict[str, object]]:
    """Return a checkout drift payload for a server's active repo paths."""
    boot = dict(boot_checkout) if isinstance(boot_checkout, dict) else {}
    if not boot:
        return None
    action = str(action_label or '').strip() or 'MCP request'
    root = getattr(repo_paths, 'root', None)
    if root is None:
        return _missing_active_root_payload(
            boot_checkout=boot,
            action_label=action,
            server_name=server_name,
        )
    return server_checkout_drift_payload(
        root=Path(root),
        boot_checkout=boot,
        action_label=action,
        server_name=server_name,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _bootstrap_current_checkout_repo_local_mcp(repo_root: Path, *, server_name: str) -> None:
    root_path = Path(repo_root).resolve()
    inspection = inspect_repo_local_configs(
        root=root_path,
        profile=authoritative_repo_local_profile(),
        python_cmd=sys.executable,
        ensure_venv_flag=False,
    )
    if not bool(inspection.get('repair_required')):
        return
    result = sync_repo_local_configs(
        root=root_path,
        check=False,
        profile=str(inspection.get('profile') or authoritative_repo_local_profile()),
        python_cmd=sys.executable,
        ensure_venv_flag=False,
    )
    error = str(result.get('error') or '').strip()
    if error:
        message = f'Current checkout repo-local MCP bootstrap failed for {server_name}: {error}'
        raise SystemExit(message)
    message = (
        f'Current checkout repo-local MCP projection changed during {server_name} MCP server startup; '
        'reconnect the agentic client so the server restarts with the current checkout.'
    )
    raise SystemExit(message)


def _server_restart_remediation() -> Dict[str, object]:
    return {
        'tool': 'restart_mcp_server',
        'restart_required': True,
        'message': (
            'Reconnect the agentic client or restart the di-effect MCP servers so they reload the '
            'current checkout.'
        ),
    }


def _missing_active_root_payload(
    *,
    boot_checkout: Mapping[str, object],
    action_label: str,
    server_name: str = '',
) -> Dict[str, object]:
    action = str(action_label or '').strip() or 'MCP request'
    server = str(server_name or boot_checkout.get('server_name') or 'mcp-server')
    message = (
        f'{server} has no active repo root for {action}; refusing the request because checkout '
        'convergence cannot be verified.'
    )
    return {
        'ok': False,
        'exit_code': SERVER_CONVERGENCE_EXIT_CODE,
        'action': action,
        'status': 'blocked',
        'blocked': True,
        'message': message,
        'blocking_reasons': [message],
        'remediation': [_server_restart_remediation()],
        'server_convergence': {
            'boot': dict(boot_checkout),
            'current': {},
        },
    }
