"""Experiment-lane candidate disposition CLI.

Responsibility: record a non-winning candidate disposition and optionally run explicit cleanup.
Usage: invoke as ``di-effect repo task-branch experiment-dispose-candidate``.
Boundary: CLI parsing and summary rendering only; cleanup delegates to tracked helpers.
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
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.paths.root import resolve_primary_checkout_root
from di_effect_tooling.repo.task_experiment.operations import ALLOWED_CANDIDATE_DISPOSITIONS
from di_effect_tooling.repo.task_experiment.operations import dispose_experiment_candidate

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Record one non-winning experiment candidate disposition.',
    add_completion=False,
)

_CANDIDATE_ARGUMENT = typer.Argument(
    ...,
    metavar='CANDIDATE',
    help='Experiment candidate name.',
)

_DISPOSITION_OPTION = typer.Option(
    ...,
    '--disposition',
    help='Candidate disposition: {}.'.format(', '.join(ALLOWED_CANDIDATE_DISPOSITIONS)),
)

_REASON_OPTION = typer.Option(
    ...,
    '--reason',
    help='Short reason for this candidate disposition.',
)

_EVIDENCE_REF_OPTION = typer.Option(
    ...,
    '--evidence-ref',
    help='Retained evidence ref under var/artifacts/ or var/evidence/. May be repeated.',
)

_RETIRE_WORKTREE_OPTION = typer.Option(
    False,
    '--retire-worktree',
    help='Retire the clean unlanded candidate worktree through task-worktree policy.',
)

_ARCHIVE_REF_OPTION = typer.Option(
    False,
    '--archive-ref',
    help='Archive a ref-only candidate branch through task-branch archive policy.',
)

_DELETE_OPTION = typer.Option(
    False,
    '--delete',
    help='Delete archived local task refs after bundle verification succeeds.',
)


@app.command()
def run(
    ctx: typer.Context,
    candidate: str = _CANDIDATE_ARGUMENT,
    experiment_slug: str = typer.Option(
        ...,
        '--experiment-slug',
        help='Experiment slug for the candidate lane.',
    ),
    disposition: str = _DISPOSITION_OPTION,
    reason: str = _REASON_OPTION,
    evidence_refs: list[str] = _EVIDENCE_REF_OPTION,
    archive_root: str | None = ARCHIVE_ROOT_OPTION,
    expected_primary_branch: str | None = EXPECTED_PRIMARY_BRANCH_OPTION,
    retire_worktree: bool = _RETIRE_WORKTREE_OPTION,
    archive_ref: bool = _ARCHIVE_REF_OPTION,
    delete: bool = _DELETE_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Dispose one non-winning experiment candidate."""
    return run_local_prepared_command(
        locals(),
        overrides={'evidence_refs': list(evidence_refs)},
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    primary_root = resolve_primary_checkout_root(current_root)
    try:
        result = dispose_experiment_candidate(
            primary_root,
            experiment_slug=str(getattr(args, 'experiment_slug', '') or ''),
            candidate=str(getattr(args, 'candidate', '') or ''),
            disposition=str(getattr(args, 'disposition', '') or ''),
            reason=str(getattr(args, 'reason', '') or ''),
            evidence_refs=tuple(getattr(args, 'evidence_refs', ()) or ()),
            current_root=current_root,
            archive_root=resolve_cli_path(getattr(args, 'archive_root', None)),
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
            retire_worktree=bool(getattr(args, 'retire_worktree', False)),
            archive_ref=bool(getattr(args, 'archive_ref', False)),
            delete=bool(getattr(args, 'delete', False)),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    message = (
        f'Disposed experiment candidate: {result.candidate} '
        f'disposition={result.disposition} evidence_refs={len(result.evidence_refs)} '
        f'report={result.disposition_path}'
    )
    emit_line(message)
    if result.retirement is not None:
        emit_line(f'Retired candidate worktree: {result.retirement.worktree_path.as_posix()}')
    elif result.archive is not None:
        emit_line(f'Archived candidate ref batch: {result.archive.archive_root.as_posix()}')
    else:
        emit_line('Candidate branch/worktree preserved; no cleanup flag was provided.')
    return 0
