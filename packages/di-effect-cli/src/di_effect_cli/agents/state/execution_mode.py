"""Execution-mode helpers for the local-first agents runtime.

Responsibility: Describe how the local control-plane runtime relates to the configured work-tracking authority.
Usage: Call build_execution_mode() from board, status, and doctor views.
Boundary: Reads policy and environment readiness only; no provider API calls or state mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_tooling.work_tracking.provider import resolve_control_plane_lock_status

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_execution_mode',
]

# ============================================================================
# Types and Constants
# ============================================================================

_LOCAL_FIRST_RUNTIME = 'control_plane'
_RUNTIME_STATE_ROOT = 'var/tools/agents'
_RUNTIME_STATE_SOURCE = 'control_plane-events'
_LOCAL_RUNTIME_OPERATIONS = (
    'task.add',
    'task.update',
    'task.move',
    'claim',
    'release',
    'note',
    'touch',
    'files',
)

# ============================================================================
# Public API
# ============================================================================


def build_execution_mode(*, local_task_count: int) -> Dict[str, object]:
    """Return the current local-vs-authority execution mode.

    Args:
        local_task_count (int): Number of tasks present in the local control-plane runtime state.

    Returns:
        Dict[str, object]: Structured execution-mode payload.
    """
    provider_status = resolve_control_plane_lock_status(
        None,
        allow_adapter_mode=False,
        enforce_single_master=True,
    )
    authority_plane = (
        str(
            provider_status.get('single_master_provider')
            or provider_status.get('provider')
            or _LOCAL_FIRST_RUNTIME
        ).strip()
        or _LOCAL_FIRST_RUNTIME
    )
    aligned = authority_plane == _LOCAL_FIRST_RUNTIME
    missing_env = _normalize_missing_env(provider_status.get('missing_env'))
    warnings = _build_execution_mode_warnings(
        authority_plane=authority_plane,
        aligned=aligned,
        missing_env=missing_env,
    )
    if aligned:
        summary = (
            'mutation plane and authority plane are both control_plane; '
            'local runtime under {0} is authoritative for this CLI'
        ).format(_RUNTIME_STATE_ROOT)
    else:
        summary = (
            'agents CLI mutates local control-plane state under {0}; '
            'configured authority plane is {1}'
        ).format(_RUNTIME_STATE_ROOT, authority_plane)
    return {
        'mode': 'aligned-local-authority' if aligned else 'local-first-split-authority',
        'local_first': True,
        'mutation_plane': _LOCAL_FIRST_RUNTIME,
        'authority_plane': authority_plane,
        'runtime_state_root': _RUNTIME_STATE_ROOT,
        'runtime_state_source': _RUNTIME_STATE_SOURCE,
        'runtime_task_count': max(0, int(local_task_count)),
        'direct_provider_mutations': aligned,
        'provider_projection_active': aligned,
        'local_only_operations': [] if aligned else list(_LOCAL_RUNTIME_OPERATIONS),
        'provider_status': dict(provider_status),
        'summary': summary,
        'warnings': warnings,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_missing_env(raw: object) -> List[str]:
    """Normalize missing-env payloads to a stable list of strings.

    Args:
        raw (object): Raw missing-env payload from provider status.

    Returns:
        List[str]: Normalized non-empty environment variable names.
    """
    if not isinstance(raw, list):
        return []
    return [str(item).strip() for item in raw if str(item).strip()]


def _build_execution_mode_warnings(
    *,
    authority_plane: str,
    aligned: bool,
    missing_env: List[str],
) -> List[str]:
    """Build stable execution-mode warning lines.

    Args:
        authority_plane (str): Configured authority plane name.
        aligned (bool): Whether mutation and authority planes are the same.
        missing_env (List[str]): Missing authority-provider environment variable names.

    Returns:
        List[str]: Warning lines describing runtime/provider misalignment.
    """
    warnings: List[str] = []
    if not aligned:
        warnings.append(
            'Configured authority plane is {0}, but this CLI writes task state to {1}.'.format(
                authority_plane,
                _RUNTIME_STATE_ROOT,
            )
        )
        warnings.append(
            'Task CRUD, claims, releases, notes, and file sync remain local runtime events for '
            'this entrypoint.'
        )
    if missing_env:
        warnings.append(
            'Authority provider environment is not ready: missing {0}.'.format(
                ', '.join(missing_env)
            )
        )
    return warnings
