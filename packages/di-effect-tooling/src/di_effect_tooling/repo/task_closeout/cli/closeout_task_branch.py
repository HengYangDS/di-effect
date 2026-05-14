"""Integrate and close out one local task branch.

Responsibility: expose task-branch closeout as one package-owned CLI surface.
Usage: invoke from the unified `di-effect repo ...` command plane or focused package tests.
Boundary: CLI parsing, summary rendering, and delegation to closeout helpers only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Optional

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.config import resolve_cli_path
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import ARCHIVE_ROOT_OPTION
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import (
    EXPECTED_PRIMARY_BRANCH_OPTION,
)
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import (
    INTEGRATION_WORKTREE_PATH_OPTION,
)
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import TASK_BRANCH_ARGUMENT
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.task_closeout.closeout import TaskCloseoutDecisionSummary
from di_effect_tooling.repo.task_closeout.closeout import closeout_task_branch

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Integrate and close out one local task branch in one explicit local-first flow.',
    add_completion=False,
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
    source_branch: str = TASK_BRANCH_ARGUMENT,
    path: Optional[str] = INTEGRATION_WORKTREE_PATH_OPTION,
    archive_root: Optional[str] = ARCHIVE_ROOT_OPTION,
    expected_primary_branch: Optional[str] = EXPECTED_PRIMARY_BRANCH_OPTION,
    promote_master: bool = _PROMOTE_MASTER_OPTION,
    delete: bool = _DELETE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Close out one task branch."""
    return run_local_prepared_command(
        locals(),
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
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
    emit_line(f'Closed out task branch: {result.branch_name}')
    if result.integration_result is None:
        emit_line(
            f'Integration step: skipped; task branch already landed in {result.primary_status.expected_branch}.'
        )
    else:
        emit_line(
            f'Integrated via {result.integration_result.integration_worktree_path.as_posix()}: replayed {len(result.integration_result.replayed_commits)} commit(s).'
        )
        if result.integration_result.promoted_release_branch:
            emit_line(
                f'Promoted release branch: {result.integration_result.promoted_release_branch}'
            )
    if result.retirement_result is not None:
        archive_result = result.retirement_result.archive_result
        emit_line(f'Removed worktree: {result.retirement_result.worktree_path.as_posix()}')
        if result.preserved_branch:
            emit_line(f'Preserved local state branch: {result.preserved_branch}')
            emit_line(
                'Preserved worktree: {}'.format(
                    result.preserved_worktree_path.as_posix()
                    if result.preserved_worktree_path is not None
                    else 'missing'
                )
            )
            emit_line(
                f'Transferred scope: {len(result.scope.tracked_paths) if result.scope is not None else 0} tracked path(s), {len(result.scope.untracked_paths) if result.scope is not None else 0} untracked path(s).'
            )
        emit_line(f'Archive root: {archive_result.archive_root.as_posix()}')
        emit_line(f'Archived task refs: {len(archive_result.archived_refs)}')
        if archive_result.archived_refs and all(
            item.deleted for item in archive_result.archived_refs
        ):
            emit_line(
                'Deleted local refs: {}'.format(
                    ', '.join(item.branch_name for item in archive_result.archived_refs),
                )
            )
    elif result.archive_result is not None:
        emit_line('Ref-only closeout: no active task worktree was present.')
        emit_line(f'Archive root: {result.archive_result.archive_root.as_posix()}')
        emit_line(f'Archived task refs: {len(result.archive_result.archived_refs)}')
        if result.archive_result.archived_refs and all(
            item.deleted for item in result.archive_result.archived_refs
        ):
            emit_line(
                'Deleted local refs: {}'.format(
                    ', '.join(item.branch_name for item in result.archive_result.archived_refs),
                )
            )
    emit_line(
        f'Primary checkout remains on {result.primary_status.expected_branch}: {result.primary_status.primary_worktree.path.as_posix()}'
    )
    if result.decision_summary is not None:
        _emit_decision_summary(result.decision_summary)
    return 0


def _emit_decision_summary(summary: TaskCloseoutDecisionSummary) -> None:
    emit_line(
        'Decision closeout summary: primary_records={} generated_artifacts={} '
        'implementation_links={} governance_docs={} metadata={} ledger_events={} risk={}'.format(
            len(summary.primary_record_paths),
            len(summary.generated_artifact_paths),
            len(summary.implementation_link_paths),
            len(summary.governance_doc_paths),
            len(summary.metadata_paths),
            len(summary.ledger_events),
            ','.join(summary.risk_labels),
        )
    )
    if summary.ledger_events:
        emit_line('Decision ledger events: {}'.format('; '.join(summary.ledger_events)))
    if summary.changed_paths:
        emit_line('Decision surface paths: {}'.format(', '.join(summary.changed_paths[:8])))
