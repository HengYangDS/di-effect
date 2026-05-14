"""Live convergence snapshot aggregation for control-plane diagnostics.

Responsibility: collapse checkout, peer heartbeat, changed-scope, and repo-local MCP facts into one machine-readable payload.
Usage: import build_convergence_snapshot() from control-plane read-model assembly.
Boundary: pure read-only aggregation only; no control-plane mutation or subprocess side effects.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence

import di_effect_cli.control_plane.core.worktree as worktree_mod
import di_effect_tooling.repo.control_plane.convergence as convergence_semantics
from di_effect_cli.control_plane.state.analysis.control.worktrees.intent import (
    build_worktree_intent_payload,
)
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.paths import path_token
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.mcp.runtime.configuration.projections.local_clients import (
    authoritative_repo_local_profile,
)
from di_effect_tooling.mcp.runtime.configuration.projections.local_clients import (
    inspect_repo_local_configs,
)
from di_effect_tooling.repo.control_plane.changed_scope import build_changed_scope_payload
from di_effect_tooling.repo.control_plane.checkout import same_worktree_root
from di_effect_tooling.repo.control_plane.mcp import project_mcp_runtime_payload
from di_effect_tooling.repo.control_plane.mcp import project_repo_local_mcp_payload
from di_effect_tooling.repo.control_plane.mcp import repo_local_mcp_warnings
from di_effect_tooling.repo.control_plane.peers.presence import build_peer_presence_summary
from di_effect_tooling.repo.runtime.process.snapshot import (
    resolve_process_start_marker as resolve_runtime_process_start_marker,
)

# ============================================================================
# Types and Constants
# ============================================================================

_STALE_PEER_SECONDS = 120

# ============================================================================
# Public API
# ============================================================================


def build_convergence_snapshot(
    *,
    paths: object,
    heartbeats: Sequence[Mapping[str, Any]],
    env: Optional[Mapping[str, str]] = None,
) -> Dict[str, Any]:
    """Return one live convergence payload for the active checkout."""
    runtime_root = path_token(
        getattr(paths, 'root', None) or getattr(paths, 'checkout_root', None),
        resolve=True,
    )
    state_root = path_token(getattr(paths, 'state_root', None), resolve=True)
    runtime_dir = path_token(getattr(paths, 'base_dir', None), resolve=True)
    current_checkout = _current_checkout_payload(paths)
    changed_scope = build_changed_scope_payload(runtime_root, env=env)
    repo_local_mcp = _repo_local_mcp_payload(runtime_root)
    peer_payload = build_peer_presence_summary(
        heartbeats,
        current_checkout=current_checkout,
        stale_after_seconds=_STALE_PEER_SECONDS,
    )
    mcp_runtime = _mcp_runtime_payload(paths, current_checkout=current_checkout)
    worktree_intent = build_worktree_intent_payload(
        paths=paths,
        current_checkout=current_checkout,
    )
    warnings = text_tokens(
        list(changed_scope.get('warnings') or [])
        + list(peer_payload.get('warnings') or [])
        + list(mcp_runtime.get('warnings') or [])
        + list(worktree_intent.get('warnings') or [])
        + repo_local_mcp_warnings(repo_local_mcp)
    )
    peer_agents = list(peer_payload.get('agents') or [])
    repo_local_present = list(repo_local_mcp.get('present_clients') or [])
    repo_local_missing = list(repo_local_mcp.get('missing_clients') or [])
    changed_scope_paths = list(changed_scope.get('paths') or [])
    payload = {
        'summary': {
            'tracked_peers': len(peer_agents),
            'active_peers': int(peer_payload.get('active_peers') or 0),
            'stale_peers': int(peer_payload.get('stale_peers') or 0),
            'changed_scope_paths': len(changed_scope_paths),
            'changed_scope_activation_skill_count': int(
                changed_scope.get('activation_skill_count') or 0
            ),
            'changed_scope_activation_pre_read_count': int(
                changed_scope.get('activation_pre_read_count') or 0
            ),
            'changed_scope_activation_during_rule_count': int(
                changed_scope.get('activation_during_rule_count') or 0
            ),
            'changed_scope_activation_post_check_count': int(
                changed_scope.get('activation_post_check_count') or 0
            ),
            'changed_scope_activation_broadcast_target_count': int(
                changed_scope.get('activation_broadcast_target_count') or 0
            ),
            'changed_scope_activation_closure_artifact_count': int(
                changed_scope.get('activation_closure_artifact_count') or 0
            ),
            'repo_local_mcp_clients_present': len(repo_local_present),
            'repo_local_mcp_clients_missing': len(repo_local_missing),
            'stale_head_peers': int(peer_payload.get('stale_head_peers') or 0),
            'mcp_runtime_servers': int(mcp_runtime.get('tracked_servers') or 0),
            'mcp_runtime_stale_servers': int(mcp_runtime.get('stale_servers') or 0),
            'worktrees_tracked': int(
                (worktree_intent.get('summary') or {}).get('tracked_worktrees') or 0
            ),
            'worktrees_dirty': int(
                (worktree_intent.get('summary') or {}).get('dirty_worktrees') or 0
            ),
            'worktree_active_openspec_changes': int(
                (worktree_intent.get('summary') or {}).get('active_openspec_changes') or 0
            ),
            'worktree_directive_drifts': int(
                (worktree_intent.get('summary') or {}).get('directive_drift_worktrees') or 0
            ),
            'current_worktree_directive_drifts': int(
                (worktree_intent.get('summary') or {}).get('current_directive_drift_worktrees') or 0
            ),
            'peer_worktree_directive_drifts': int(
                (worktree_intent.get('summary') or {}).get('peer_directive_drift_worktrees') or 0
            ),
            'worktree_mutation_disabled': int(
                (worktree_intent.get('summary') or {}).get('mutation_disabled_worktrees') or 0
            ),
            'current_worktree_mutation_disabled': int(
                (worktree_intent.get('summary') or {}).get('current_mutation_disabled_worktrees')
                or 0
            ),
        },
        'current_checkout': current_checkout,
        'control_plane': {
            'checkout_root': runtime_root,
            'state_root': state_root,
            'runtime_dir': runtime_dir,
        },
        'changed_scope': changed_scope,
        'worktree_intent': worktree_intent,
        'repo_local_mcp': repo_local_mcp,
        'mcp_runtime': mcp_runtime,
        'peers': {
            'tracked_agents': len(peer_agents),
            'active_agents': int(peer_payload.get('active_peers') or 0),
            'stale_agents': int(peer_payload.get('stale_peers') or 0),
            'stale_head_agents': int(peer_payload.get('stale_head_peers') or 0),
            'agents': peer_agents,
        },
        'warnings': warnings,
    }
    payload['readiness'] = convergence_semantics.convergence_readiness(payload)
    return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _current_checkout_payload(paths: object) -> Dict[str, Any]:
    checkout_root = getattr(paths, 'checkout_root', None) or getattr(paths, 'root', None)
    primary_root = getattr(paths, 'state_root', None) or checkout_root
    branch = text_token(worktree_mod.git_current_branch(cwd=checkout_root))
    head_sha = text_token(worktree_mod.git_head_sha(cwd=checkout_root))
    checkout_kind = 'primary' if same_worktree_root(checkout_root, primary_root) else 'linked'
    return worktree_mod.checkout_metadata_payload(
        checkout_root=checkout_root,
        checkout_branch=branch,
        checkout_head_sha=head_sha,
        checkout_kind=checkout_kind,
        primary_root=primary_root,
        primary_expected_branch=worktree_mod.primary_integration_branch(),
    )


def _repo_local_mcp_payload(root: str) -> Dict[str, Any]:
    root_path = Path(root) if root else Path.cwd()
    expected_profile = authoritative_repo_local_profile()
    inspection = inspect_repo_local_configs(
        root=root_path,
        profile=expected_profile,
        python_cmd=sys.executable,
        ensure_venv_flag=False,
    )
    return project_repo_local_mcp_payload(
        inspection,
        expected_profile=expected_profile,
    )


def _mcp_runtime_payload(paths: object, *, current_checkout: Mapping[str, Any]) -> Dict[str, Any]:
    """Return generic MCP server runtime state projected into convergence."""
    base_dir = getattr(paths, 'base_dir', None)
    runtime_dir = Path(base_dir) / 'mcp_servers' if base_dir else Path()
    if not base_dir or not runtime_dir.exists():
        return {
            'tracked_servers': 0,
            'stale_servers': 0,
            'servers': [],
            'warnings': [],
        }
    records = []
    for path in sorted(runtime_dir.glob('*.json')):
        if path.name == 'events.jsonl':
            continue
        raw = _load_json_mapping(path)
        if not raw:
            continue
        pid = int_token(raw.get('pid'))
        pid_alive = _process_alive(pid)
        recorded_start_marker = text_token(raw.get('process_start_marker'))
        current_start_marker = (
            _process_start_marker(pid) if pid_alive and recorded_start_marker else ''
        )
        records.append(
            {
                **raw,
                'runtime_name': path.stem,
                'pid_alive': pid_alive,
                'current_process_start_marker': current_start_marker,
            }
        )
    return project_mcp_runtime_payload(records, current_checkout=current_checkout)


def _load_json_mapping(path: Path) -> Dict[str, Any]:
    try:
        return load_json_mapping(path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return {}


def _process_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def _process_start_marker(pid: int) -> str:
    return text_token(resolve_runtime_process_start_marker(pid))
