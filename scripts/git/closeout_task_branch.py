#!/usr/bin/env python
"""Integrate and close out one local task branch.

Responsibility: Reuse the tracked local integration helper, then retire the linked task worktree or
archive the local task ref as appropriate.
Usage: Run via ``python -m scripts.git.closeout_task_branch <task-branch>`` from the primary or
another linked checkout.
Boundary: Delegates git mutations to the existing integration and cleanup helpers.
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
from di_effect_tooling.repo.task_closeout import closeout_task_branch

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Integrate and close out one local task branch in one explicit local-first flow.',
    add_completion=False,
)

_SOURCE_BRANCH_ARGUMENT = typer.Argument(
    ...,
    metavar='TASK_BRANCH',
    help='Task branch suffix or full task/* branch name.',
)
_PATH_OPTION = typer.Option(
    None,
    '--path',
    help='Explicit integration-worktree path override.',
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
_PROMOTE_MASTER_OPTION = typer.Option(
    False,
    '--promote-master',
    help='Fast-forward the canonical release branch from the integrated dev result.',
)
_DELETE_OPTION = typer.Option(
    False,
    '--delete',
    help='Delete archived local task refs after bundle verification succeeds.',
)


@app.command()
def run(
    ctx: typer.Context,
    source_branch: str = _SOURCE_BRANCH_ARGUMENT,
    path: Optional[str] = _PATH_OPTION,
    archive_root: Optional[str] = _ARCHIVE_ROOT_OPTION,
    expected_primary_branch: Optional[str] = _EXPECTED_PRIMARY_BRANCH_OPTION,
    promote_master: bool = _PROMOTE_MASTER_OPTION,
    delete: bool = _DELETE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Close out one task branch."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        source_branch=source_branch,
        path=path,
        archive_root=archive_root,
        expected_primary_branch=expected_primary_branch,
        promote_master=promote_master,
        delete=delete,
    )
    return _run(args, current_root=repo_root())


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace, *, current_root: Path) -> int:
    """Run one explicit task-closeout cycle."""
    target_path = resolve_cli_path(getattr(args, 'path', None))
    archive_root = resolve_cli_path(getattr(args, 'archive_root', None))
    try:
        result = closeout_task_branch(
            current_root,
            branch_name=getattr(args, 'source_branch', ''),
            current_root=current_root,
            target_path=target_path,
            archive_root=archive_root,
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
            promote_release=bool(getattr(args, 'promote_master', False)),
            delete=bool(getattr(args, 'delete', False)),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    emit_line('Closed out task branch: {0}'.format(result.branch_name))
    if result.integration_result is None:
        emit_line(
            'Integration step: skipped; task branch already landed in {0}.'.format(
                result.primary_status.expected_branch,
            )
        )
    else:
        emit_line(
            'Integrated via {0}: replayed {1} commit(s).'.format(
                result.integration_result.integration_worktree_path.as_posix(),
                len(result.integration_result.replayed_commits),
            )
        )
        if result.integration_result.promoted_release_branch:
            emit_line(
                'Promoted release branch: {0}'.format(
                    result.integration_result.promoted_release_branch,
                )
            )
    if result.retirement_result is not None:
        archive_result = result.retirement_result.archive_result
        emit_line('Removed worktree: {0}'.format(result.retirement_result.worktree_path.as_posix()))
        emit_line('Archive root: {0}'.format(archive_result.archive_root.as_posix()))
        emit_line('Archived task refs: {0}'.format(len(archive_result.archived_refs)))
        if archive_result.archived_refs and all(
            item.deleted for item in archive_result.archived_refs
        ):
            emit_line(
                'Deleted local refs: {0}'.format(
                    ', '.join(item.branch_name for item in archive_result.archived_refs),
                )
            )
    elif result.archive_result is not None:
        emit_line('Ref-only closeout: no active task worktree was present.')
        emit_line('Archive root: {0}'.format(result.archive_result.archive_root.as_posix()))
        emit_line('Archived task refs: {0}'.format(len(result.archive_result.archived_refs)))
        if result.archive_result.archived_refs and all(
            item.deleted for item in result.archive_result.archived_refs
        ):
            emit_line(
                'Deleted local refs: {0}'.format(
                    ', '.join(item.branch_name for item in result.archive_result.archived_refs),
                )
            )
    emit_line(
        'Primary checkout remains on {0}: {1}'.format(
            result.primary_status.expected_branch,
            result.primary_status.primary_worktree.path.as_posix(),
        )
    )
    return 0
<<<<<<< HEAD
||||||| cdf0a5b61


def _resolve_target_path(raw_path: Optional[str]) -> Optional[Path]:
    """Resolve one optional path override."""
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
