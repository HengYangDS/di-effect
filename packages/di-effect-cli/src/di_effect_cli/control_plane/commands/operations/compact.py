"""Control-plane carrier compaction command.

Responsibility: physically compact oversized control-plane carriers and archive originals.
Usage: call run_compact() from root CLI wiring.
Boundary: command orchestration only; row compaction lives in repo.chronicle.
"""

# ============================================================================
# Imports
# ============================================================================

import sys

from di_effect_cli.control_plane.core.worktree import checkout_single_writer_error
from di_effect_cli.control_plane.io.output import emit_json
from di_effect_cli.control_plane.io.output import fail
from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_cli.control_plane.state.analysis.control.snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.control_plane.state.runtime.directives import sync_active_directive
from di_effect_cli.control_plane.state.views.board import sync_control_plane_views
from di_effect_tooling.repo.chronicle.compaction import compact_chronicle_file
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def run_compact(args: RuntimeNamespace) -> int:
    """Compact oversized control-plane carriers."""
    paths = get_paths()
    if not bool(getattr(args, 'dry_run', False)):
        session_error = checkout_single_writer_error(paths.root)
        if session_error:
            return fail(session_error)
    try:
        result = compact_chronicle_file(
            paths.chronicle_file,
            archive_dir=paths.base_dir / 'archive',
            dry_run=bool(getattr(args, 'dry_run', False)),
        )
    except (OSError, TypeError, UnicodeDecodeError, ValueError) as exc:
        return fail(f'Control-plane compaction failed: {exc}')
    if _should_sync_views(result):
        sync_active_directive(paths=paths, enforce_single_writer=False)
        sync_control_plane_views(
            snapshot=resolve_control_plane_snapshot(paths=paths),
            emit_coordination_events=False,
            enforce_single_writer=False,
        )
    if bool(getattr(args, 'json', False) or getattr(args, 'json_lines', False)):
        emit_json(result, json_lines=bool(getattr(args, 'json_lines', False)))
        return 0
    _emit_compact_summary(result)
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _should_sync_views(result: object) -> bool:
    return isinstance(result, dict) and str(result.get('status') or '') == 'compacted'


def _emit_compact_summary(result: object) -> None:
    payload = result if isinstance(result, dict) else {}
    status = str(payload.get('status') or 'unknown')
    rows = int(payload.get('row_count') or 0)
    changed = int(payload.get('changed_row_count') or 0)
    saved = int(payload.get('bytes_saved') or 0)
    archive_path = str(payload.get('archive_path') or '').strip()
    sys.stdout.write(
        'Control-plane compact: status={}, rows={}, changed={}, bytes-saved={}\n'.format(
            status,
            rows,
            changed,
            saved,
        )
    )
    if archive_path:
        sys.stdout.write(f'Archive: {archive_path}\n')
