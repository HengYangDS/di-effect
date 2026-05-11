"""Explicit authority-sync boundary for the local-first control-plane CLI.

Responsibility: reject external authority projection unless a new projection
kernel is deliberately attached to the control plane.
Usage: call ``run_project()`` from CLI wiring.
Boundary: provider readiness and command reporting only; no legacy sync runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_cli.control_plane.core.worktree import checkout_single_writer_error
from di_effect_cli.control_plane.io.output import emit_json
from di_effect_cli.control_plane.io.output import fail
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.work_tracking.providers import default_adapter_provider
from di_effect_tooling.work_tracking.runtime.provider import resolve_control_plane_lock_status

# ============================================================================
# Types and Constants
# ============================================================================

_LOCAL_RUNTIME_PROVIDER = 'control_plane'
_RETIRED_PROJECTION_MESSAGE = (
    'External authority projection is not available: the legacy work_tracking.sync runtime '
    'was removed during kernel convergence. Rebuild projection on the current control-plane '
    'task kernel before enabling this command.'
)

# ============================================================================
# Public API
# ============================================================================


def run_project(args: RuntimeNamespace) -> int:
    """Reject legacy external authority projection with structured diagnostics."""
    root = repo_root()
    session_error = checkout_single_writer_error(root)
    if session_error:
        return fail(session_error)

    authority_provider = default_adapter_provider(_LOCAL_RUNTIME_PROVIDER)
    if not authority_provider or authority_provider == _LOCAL_RUNTIME_PROVIDER:
        return fail(
            'No external authority adapter is configured; explicit provider projection is not available.'
        )

    authority_status = resolve_control_plane_lock_status(
        authority_provider,
        allow_adapter_mode=True,
        enforce_single_master=False,
    )
    payload = _projection_unavailable_payload(authority_status)
    if bool(getattr(args, 'json', False) or getattr(args, 'json_lines', False)):
        emit_json(payload, json_lines=bool(getattr(args, 'json_lines', False)))
        return 1
    return fail(_RETIRED_PROJECTION_MESSAGE)


# ============================================================================
# Private Helpers
# ============================================================================


def _projection_unavailable_payload(authority_status: Dict[str, object]) -> Dict[str, object]:
    """Return the structured failure payload for retired authority projection."""
    return {
        'status': 'unavailable',
        'command_surface': 'control-plane.project',
        'reason': 'legacy_work_tracking_sync_removed',
        'message': _RETIRED_PROJECTION_MESSAGE,
        'authority_status': dict(authority_status),
    }
