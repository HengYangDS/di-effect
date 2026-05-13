"""Runtime projection for tracked agent directives.

Responsibility: project the tracked active directive into the local control-plane runtime.
Usage: import from board, heartbeat, or task/lease commands before control-plane reads or writes.
Boundary: reads tracked directive JSON and writes one runtime projection file only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional

from di_effect_cli.control_plane.core.time import now_ts
from di_effect_cli.control_plane.core.worktree import require_checkout_single_writer
from di_effect_cli.control_plane.io.json import read_json
from di_effect_cli.control_plane.io.json import write_json
from di_effect_cli.control_plane.io.paths import ensure_layout
from di_effect_cli.control_plane.io.paths import resolve_runtime_paths
from di_effect_tooling.repo.control_plane.directives import build_runtime_directive_projection
from di_effect_tooling.repo.control_plane.directives import load_active_command_plane_directive

# ============================================================================
# Public API
# ============================================================================


def load_active_directive(*, paths: Optional[object] = None) -> Dict[str, object]:
    """Return the current tracked active directive for the checkout root."""
    runtime_paths = resolve_runtime_paths(paths)
    return load_active_command_plane_directive(runtime_paths.root)


def load_runtime_directive(*, paths: Optional[object] = None) -> Dict[str, object]:
    """Return the current runtime directive projection, materializing it if needed."""
    runtime_paths = resolve_runtime_paths(paths)
    payload = read_json(runtime_paths.directive_file) or {}
    if payload:
        return payload
    return _runtime_directive_payload(runtime_paths)


def sync_active_directive(
    *,
    paths: Optional[object] = None,
    enforce_single_writer: bool = True,
    current_agent_id: object = None,
) -> Dict[str, object]:
    """Sync the tracked directive into the runtime projection file and return the payload."""
    runtime_paths = resolve_runtime_paths(paths)
    if enforce_single_writer:
        require_checkout_single_writer(
            getattr(runtime_paths, 'root', None) or getattr(runtime_paths, 'checkout_root', None),
            current_agent_id=current_agent_id,
        )
    payload = _runtime_directive_payload(runtime_paths)
    if not payload:
        return {}
    ensure_layout(paths=runtime_paths)
    current = read_json(runtime_paths.directive_file) or {}
    if current != payload:
        write_json(runtime_paths.directive_file, payload)
    return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _runtime_directive_payload(runtime_paths: object) -> Dict[str, object]:
    directive = load_active_directive(paths=runtime_paths)
    if not directive:
        return {}
    return build_runtime_directive_projection(directive, projected_at=now_ts())
