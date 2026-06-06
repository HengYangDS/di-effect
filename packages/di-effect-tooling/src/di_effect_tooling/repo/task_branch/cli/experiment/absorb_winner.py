"""Experiment-lane winner absorption CLI.

Responsibility: absorb one selected experiment candidate through normal task closeout.
Usage: invoke as ``di-effect repo task-branch experiment-absorb-winner``.
Boundary: CLI parsing and summary rendering only; closeout delegates to tracked helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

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
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.paths.root import resolve_primary_checkout_root
from di_effect_tooling.repo.task_experiment.operations import absorb_experiment_winner

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Absorb one selected experiment candidate through task closeout.',
    add_completion=False,
)

_WINNER_ARGUMENT = typer.Argument(
    ...,
    metavar='WINNER_CANDIDATE',
    help='Selected experiment candidate name.',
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
    winner_candidate: str = _WINNER_ARGUMENT,
    experiment_slug: str = typer.Option(
        ...,
        '--experiment-slug',
        help='Experiment slug for the candidate lane.',
    ),
    path: str | None = INTEGRATION_WORKTREE_PATH_OPTION,
    archive_root: str | None = ARCHIVE_ROOT_OPTION,
    expected_primary_branch: str | None = EXPECTED_PRIMARY_BRANCH_OPTION,
    promote_master: bool = _PROMOTE_MASTER_OPTION,
    delete: bool = _DELETE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Absorb one selected experiment candidate."""
    return run_local_prepared_command(
        locals(),
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    primary_root = resolve_primary_checkout_root(current_root)
    try:
        result = absorb_experiment_winner(
            primary_root,
            experiment_slug=str(getattr(args, 'experiment_slug', '') or ''),
            winner_candidate=str(getattr(args, 'winner_candidate', '') or ''),
            current_root=current_root,
            target_path=resolve_cli_path(getattr(args, 'path', None)),
            archive_root=resolve_cli_path(getattr(args, 'archive_root', None)),
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
            promote_release=bool(getattr(args, 'promote_master', False)),
            delete=bool(getattr(args, 'delete', False)),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    closeout = result.closeout
    emit_line(f'Absorbed experiment winner: {result.winner_candidate}')
    emit_line(f'Winner task branch: {result.branch_name}')
    emit_line(f'Retained evidence refs: {len(result.evidence_refs)}')
    if closeout.integration_result is None:
        primary_branch = closeout.primary_status.expected_branch
        emit_line(f'Integration step: skipped; task branch already landed in {primary_branch}.')
    else:
        emit_line(
            f'Integrated via {closeout.integration_result.integration_worktree_path.as_posix()}: '
            f'replayed {len(closeout.integration_result.replayed_commits)} commit(s).'
        )
    if closeout.retirement_result is not None:
        emit_line(f'Removed worktree: {closeout.retirement_result.worktree_path.as_posix()}')
    elif closeout.archive_result is not None:
        emit_line('Ref-only closeout: no active candidate worktree was present.')
    emit_line(
        f'Primary checkout remains on {closeout.primary_status.expected_branch}: '
        f'{closeout.primary_status.primary_worktree.path.as_posix()}'
    )
    return 0
