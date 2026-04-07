#!/usr/bin/env python
"""Retire landed active task worktrees through one canonical local-only surface.

Responsibility: Retire clean landed task worktrees directly and preserve dirty local state before
source retirement when needed.
Usage: Run via ``python -m scripts.git.retire_landed_task_worktrees <task-branch>...`` from the
primary or another linked checkout.
Boundary: Delegates reconciliation, preservation, and retirement semantics to repo-local helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.landed_task_retirement import retire_landed_task_worktree
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Retire one or more landed active task worktrees through one local-only flow.',
    add_completion=False,
)

_BRANCHES_ARGUMENT = typer.Argument(
    ...,
    metavar='TASK_BRANCH...',
    help='One or more task branch suffixes or full task/* branch names.',
)
_EXPECTED_PRIMARY_BRANCH_OPTION = typer.Option(
    None,
    '--expected-primary-branch',
    help='Override the expected primary integration branch (default: dev).',
)
_DELETE_OPTION = typer.Option(
    False,
    '--delete',
    help='Delete retired local task refs after archive + bundle verification succeed.',
)


@app.command()
def run(
    ctx: typer.Context,
    branch_names: List[str] = _BRANCHES_ARGUMENT,
    expected_primary_branch: Optional[str] = _EXPECTED_PRIMARY_BRANCH_OPTION,
    delete: bool = _DELETE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Retire one or more landed task worktrees."""
    args = SimpleNamespace(
        branch_names=list(branch_names),
        expected_primary_branch=expected_primary_branch,
        delete=delete,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args, current_root=repo_root())


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace, *, current_root: Path) -> int:
    """Run one or more landed-task retirement cycles."""
    results = []
    try:
        for branch_name in getattr(args, 'branch_names', ()):
            results.append(
                retire_landed_task_worktree(
                    current_root,
                    source_branch=branch_name,
                    current_root=current_root,
                    expected_primary_branch=str(
                        getattr(args, 'expected_primary_branch', '') or ''
                    ).strip()
                    or None,
                    delete=bool(getattr(args, 'delete', False)),
                )
            )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    final_status = None
    for result in results:
        final_status = result.retirement_result.archive_result.primary_status
        archive_result = result.retirement_result.archive_result
        emit_line('Retired landed task branch: {0}'.format(result.source_entry.branch_name))
        emit_line('Removed worktree: {0}'.format(result.retirement_result.worktree_path.as_posix()))
        if result.preserved_branch:
            emit_line('Preserved local state branch: {0}'.format(result.preserved_branch))
            emit_line(
                'Preserved worktree: {0}'.format(
                    result.preserved_worktree_path.as_posix()
                    if result.preserved_worktree_path is not None
                    else 'missing'
                )
            )
            emit_line(
                'Transferred scope: {0} tracked path(s), {1} untracked path(s).'.format(
                    len(result.scope.tracked_paths) if result.scope is not None else 0,
                    len(result.scope.untracked_paths) if result.scope is not None else 0,
                )
            )
        emit_line('Archive root: {0}'.format(archive_result.archive_root.as_posix()))
        emit_line('Archived task refs: {0}'.format(len(archive_result.archived_refs)))
        if archive_result.archived_refs and all(
            item.deleted for item in archive_result.archived_refs
        ):
            emit_line(
                'Deleted local refs: {0}'.format(
                    ', '.join(item.branch_name for item in archive_result.archived_refs)
                )
            )
        else:
            emit_line('Local refs preserved; re-run with --delete to remove them.')
    if final_status is not None:
        emit_line(
            'Primary checkout remains on {0}: {1}'.format(
                final_status.expected_branch,
                final_status.primary_worktree.path.as_posix(),
            )
        )
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
