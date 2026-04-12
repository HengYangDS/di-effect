#!/usr/bin/env python
"""Recover hidden JetBrains shelf state into explicit task-worktree state.

Responsibility: Surface `.idea/shelf` into visible git-backed work while preserving source patches
under `var/`.
Usage: Run via ``python -m scripts.git.recover_ide_shelf`` from the checkout that owns the shelf.
Boundary: May create or reuse one linked task worktree, archive the shelf tree, apply patch
payloads, and optionally delete the source shelf before repairing the primary checkout.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.config import resolve_cli_path
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.ide_shelf_recovery import recover_ide_shelf
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Recover hidden `.idea/shelf` state into explicit task-worktree changes.',
    add_completion=False,
)

_BRANCH_OPTION = typer.Option(
    None,
    '--branch',
    help='Target task branch or suffix (default: timestamped shelf-recovery branch).',
)
_PATH_OPTION = typer.Option(
    None,
    '--path',
    help='Explicit target worktree path override.',
)
_BASE_REF_OPTION = typer.Option(
    None,
    '--base-ref',
    help='Explicit base ref override for new task branches.',
)
_DROP_SOURCE_OPTION = typer.Option(
    False,
    '--drop-source',
    help='Delete `.idea/shelf` after the recovery archive and patch apply succeed.',
)
_REPAIR_PRIMARY_OPTION = typer.Option(
    False,
    '--repair-primary',
    help='Repair the primary checkout back to dev after --drop-source succeeds.',
)
_EXPECTED_PRIMARY_BRANCH_OPTION = typer.Option(
    None,
    '--expected-primary-branch',
    help='Override the expected primary integration branch (default: dev).',
)


@app.command()
def run(
    ctx: typer.Context,
    branch: Optional[str] = _BRANCH_OPTION,
    path: Optional[str] = _PATH_OPTION,
    base_ref: Optional[str] = _BASE_REF_OPTION,
    drop_source: bool = _DROP_SOURCE_OPTION,
    repair_primary: bool = _REPAIR_PRIMARY_OPTION,
    expected_primary_branch: Optional[str] = _EXPECTED_PRIMARY_BRANCH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Recover one hidden `.idea/shelf` tree."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        branch=branch,
        path=path,
        base_ref=base_ref,
        drop_source=drop_source,
        repair_primary=repair_primary,
        expected_primary_branch=expected_primary_branch,
    )
    return _run(args, current_root=repo_root())


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace, *, current_root: Path) -> int:
    """Run one IDE shelf recovery cycle."""
    target_path = resolve_cli_path(getattr(args, 'path', None))
    try:
        result = recover_ide_shelf(
            current_root,
            current_root=current_root,
            branch_name=getattr(args, 'branch', None),
            target_path=target_path,
            base_ref=str(getattr(args, 'base_ref', '') or '').strip() or None,
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
            drop_source=bool(getattr(args, 'drop_source', False)),
            repair_primary=bool(getattr(args, 'repair_primary', False)),
        )
    except RuntimeError as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    action = _target_action_label(result)
    emit_line('{0} worktree: {1}'.format(action, result.target_root.as_posix()))
    emit_line('Recovery branch: {0}'.format(result.target_branch))
    emit_line('Recovered shelf entries: {0}'.format(len(result.entries)))
    emit_line('Affected paths: {0}'.format(len(result.applied_paths)))
    emit_line('Archived source shelf: {0}'.format(result.archive_root.as_posix()))
    if result.dropped_source:
        emit_line('Source shelf removed from checkout.')
    else:
        emit_line('Source shelf preserved in place; re-run with --drop-source to clear it.')
    if result.primary_repaired:
        emit_line('Primary checkout repaired to {0}.'.format(result.source_status.expected_branch))
    return 0


def _target_action_label(result) -> str:
    """Return the human-facing action label for the target worktree."""
    if result.bootstrap is None:
        return 'Reused current'
    if result.bootstrap.created:
        return 'Created'
    return 'Reused'
<<<<<<< HEAD
||||||| cdf0a5b61


def _resolve_target_path(raw_path: Optional[str]) -> Optional[Path]:
    """Resolve one optional target path override."""
    token = str(raw_path or '').strip()
    if not token:
        return None
    candidate = Path(token).expanduser()
    if not candidate.is_absolute():
        candidate = (Path.cwd() / candidate).resolve()
    return candidate.resolve()


=======


>>>>>>> dev
# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
