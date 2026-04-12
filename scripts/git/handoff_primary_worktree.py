#!/usr/bin/env python
"""Hand off dirty primary-checkout changes into a linked task worktree.

Responsibility: Preserve dirty primary-worktree scope in a clean linked task worktree.
Usage: Run via ``python -m scripts.git.handoff_primary_worktree`` from the primary checkout.
Boundary: May create or reuse one linked task worktree, copy dirty scope into it, and optionally
drop the source scope before repairing the primary checkout.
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
from di_effect_tooling.repo.dirty_worktree_handoff import handoff_primary_dirty_worktree
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Move dirty primary-checkout changes into a linked task worktree.',
    add_completion=False,
)

_BRANCH_OPTION = typer.Option(
    None,
    '--branch',
    help='Target task branch or suffix (default: timestamped primary-preserve branch).',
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
    help='Remove the transferred dirty scope from the primary checkout after handoff succeeds.',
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
    """Hand off dirty primary-worktree scope."""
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
    """Run one dirty-primary handoff cycle."""
    target_path = resolve_cli_path(getattr(args, 'path', None))
    try:
        result = handoff_primary_dirty_worktree(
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
    emit_line('Handoff task branch: {0}'.format(result.task_branch))
    emit_line('Target worktree: {0}'.format(result.worktree_path.as_posix()))
    emit_line(
        'Transferred scope: {0} tracked path(s), {1} untracked path(s).'.format(
            len(result.scope.tracked_paths),
            len(result.scope.untracked_paths),
        )
    )
    if result.dropped_from_source:
        emit_line('Primary dirty scope removed from source checkout.')
    else:
        emit_line('Primary checkout was preserved in place; re-run with --drop-source to clear it.')
    if result.primary_repaired:
        emit_line('Primary checkout repaired to {0}.'.format(result.source_status.expected_branch))
    return 0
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
