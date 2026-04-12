#!/usr/bin/env python
"""Retire one landed task worktree and archive the local task ref.

Responsibility: Remove one clean linked task worktree and archive/delete the backing local task ref.
Usage: Run via ``python -m scripts.git.retire_task_worktree <task-branch>`` from the primary or
another linked checkout.
Boundary: Delegates retirement semantics to repo-local task-worktree retirement helpers.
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
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.task_worktree_retirement import retire_task_worktree

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Retire one landed task worktree and archive the backing local task ref.',
    add_completion=False,
)

_BRANCH_ARGUMENT = typer.Argument(
    ...,
    metavar='TASK_BRANCH',
    help='Task branch suffix or full task/* branch name.',
)
_ARCHIVE_ROOT_OPTION = typer.Option(
    None,
    '--archive-root',
    help='Explicit archive batch root override.',
)
_EXPECTED_PRIMARY_BRANCH_OPTION = typer.Option(
    None,
    '--expected-primary-branch',
    help='Override the expected primary integration branch (default: dev).',
)
_DELETE_OPTION = typer.Option(
    False,
    '--delete',
    help='Delete the local task ref after archive + bundle verification succeed.',
)


@app.command()
def run(
    ctx: typer.Context,
    branch: str = _BRANCH_ARGUMENT,
    archive_root: Optional[str] = _ARCHIVE_ROOT_OPTION,
    expected_primary_branch: Optional[str] = _EXPECTED_PRIMARY_BRANCH_OPTION,
    delete: bool = _DELETE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Retire one task worktree."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        branch=branch,
        archive_root=archive_root,
        expected_primary_branch=expected_primary_branch,
        delete=delete,
    )
    return _run(args, current_root=repo_root())


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace, *, current_root: Path) -> int:
    """Run one task-worktree retirement cycle."""
    resolved_archive_root = resolve_cli_path(getattr(args, 'archive_root', None))
    try:
        result = retire_task_worktree(
            current_root,
            branch_name=getattr(args, 'branch', ''),
            current_root=current_root,
            archive_root=resolved_archive_root,
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
            delete=bool(getattr(args, 'delete', False)),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    archive_result = result.archive_result
    emit_line('Retired task branch: {0}'.format(result.branch_name))
    emit_line('Removed worktree: {0}'.format(result.worktree_path.as_posix()))
    emit_line('Archive root: {0}'.format(archive_result.archive_root.as_posix()))
    emit_line('Archived task refs: {0}'.format(len(archive_result.archived_refs)))
    for item in archive_result.archived_refs:
        emit_line('Archived {0}: {1}'.format(item.branch_name, item.bundle_path.as_posix()))
    if archive_result.archived_refs and all(item.deleted for item in archive_result.archived_refs):
        emit_line(
            'Deleted local refs: {0}'.format(
                ', '.join(item.branch_name for item in archive_result.archived_refs)
            )
        )
    else:
        emit_line('Local refs preserved; re-run with --delete to remove them.')
    emit_line(
        'Primary checkout remains on {0}: {1}'.format(
            archive_result.primary_status.expected_branch,
            archive_result.primary_status.primary_worktree.path.as_posix(),
        )
    )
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
