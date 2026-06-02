"""Primary-worktree mutation CLI.

Responsibility: keep implementation commits inside linked task worktrees.
Usage: invoke via `di-effect repo check worktree primary-mutation`.
Boundary: reads git worktree state and staged index scope only; never mutates repo state.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated

from di_effect_tooling.cli.reporting.checks.result.status import StatusCheckResult
from di_effect_tooling.cli.reporting.checks.result.status import run_status_check
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.process.commands.execution.run import run_command as execute_process_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.env.hosted_ci import is_hosted_ci_environment
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Primary worktree commit isolation'
_STAGED_PREVIEW_LIMIT = 5
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.worktree.primary-mutation')
_BOOTSTRAP_COMMAND = build_command_plane_tool_text(
    'repo.task-worktree.create', '<task-id>', '--ide-apply', '--open-pycharm'
)
_INTEGRATE_COMMAND = build_command_plane_tool_text(
    'repo.task-branch.integrate', '<task-branch>', '[--promote-master]'
)
_HANDOFF_COMMAND = build_command_plane_tool_text('repo.task-worktree.handoff-primary')
_REPAIR_COMMAND = build_command_plane_tool_text('repo.check.worktree.primary-branch', '--repair')
CHECK_HINT = (
    'Keep the primary checkout on dev for coordination only. '
    'Create or reuse a linked task worktree for implementation, '
    f'use `{_INTEGRATE_COMMAND}` to replay a finished task branch, '
    f'or use `{_HANDOFF_COMMAND}` when dirty primary scope must be handed off first.'
)
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Check that tracked repo changes are not committed from the primary checkout.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    *,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Run the primary-worktree mutation check."""
    args = prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    return run(args)


# ============================================================================
# Public API
# ============================================================================


def run(_args: object) -> int:
    """Run the primary-worktree mutation check from a prepared namespace."""
    return _run(root=repo_root(), env=os.environ)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(*, root: Path, env: Mapping[str, str]) -> int:
    return run_status_check(CHECK_TITLE, _evaluate, root=root, env=env, hint=CHECK_HINT)


def _evaluate(*, root: Path, env: Mapping[str, str]) -> StatusCheckResult:
    if is_hosted_ci_environment(env):
        return StatusCheckResult(
            status='skip',
            detail='hosted CI checkouts are ephemeral and do not use the local primary-worktree mutation invariant',
        )
    try:
        status = evaluate_primary_worktree_branch(root, current_root=root)
    except RuntimeError as exc:
        return StatusCheckResult(status='fail', issues=(str(exc),))
    staged_paths = _staged_tracked_files(root)
    if staged_paths is None:
        return StatusCheckResult(
            status='fail',
            rows=_status_rows(status, ()),
            issues=('Unable to determine staged tracked files from the git index.',),
        )
    staged = tuple(staged_paths)
    if not status.primary_matches_expected:
        return StatusCheckResult(
            status='fail',
            rows=_status_rows(status, staged),
            issues=_drift_issues(status),
        )
    if not status.primary_is_current:
        return StatusCheckResult(status='pass', detail=_pass_detail(status, staged))
    if not staged:
        return StatusCheckResult(status='pass', detail=_pass_detail(status, staged))
    return StatusCheckResult(
        status='fail',
        rows=_status_rows(status, staged),
        issues=_mutation_issues(status, staged),
    )


def _status_rows(status: PrimaryWorktreeStatus, staged_paths: tuple[str, ...]) -> tuple:
    rows = [
        ('Current checkout', status.current_worktree.path.as_posix()),
        ('Current branch', status.current_worktree.branch or 'DETACHED'),
        ('Checkout kind', 'primary' if status.primary_is_current else 'linked'),
        ('Primary worktree', status.primary_worktree.path.as_posix()),
        ('Primary branch', status.primary_worktree.branch or 'DETACHED'),
        ('Expected branch', status.expected_branch),
        ('Staged tracked files', str(len(staged_paths))),
    ]
    preview = _staged_preview(staged_paths)
    if preview:
        rows.append(('Staged preview', preview))
    return tuple(rows)


def _drift_issues(status: PrimaryWorktreeStatus) -> tuple[str, ...]:
    issues = [
        f'Primary checkout must remain on {status.expected_branch} before commit-isolation checks can pass.',
        f'Run `{_REPAIR_COMMAND}` from a clean checkout first.',
    ]
    if status.primary_is_dirty:
        issues.append(
            'Primary checkout is dirty, so branch repair is blocked until those edits are resolved.'
        )
        issues.append(
            f'Use `{_HANDOFF_COMMAND}` to preserve the dirty scope in a linked task worktree before branch repair.'
        )
    return tuple(issues)


def _mutation_issues(
    status: PrimaryWorktreeStatus,
    staged_paths: tuple[str, ...],
) -> tuple[str, ...]:
    preview = _staged_preview(staged_paths)
    issues = [
        'Refusing to commit tracked repo changes from the primary checkout.',
        f'Primary checkout {status.primary_worktree.path.as_posix()} is reserved for coordination and shared runtime state on {status.expected_branch}.',
        f'Create or reuse a linked task worktree first: `{_BOOTSTRAP_COMMAND}`',
        f'For finished task branches, replay integration through the dedicated integration worktree: `{_INTEGRATE_COMMAND}`',
    ]
    if preview:
        issues.append(f'Move the staged scope into the task worktree before committing: {preview}.')
    return tuple(issues)


def _pass_detail(status: PrimaryWorktreeStatus, staged_paths: tuple[str, ...]) -> str:
    if status.primary_is_current:
        return (
            f'validated primary checkout on {status.expected_branch} with no staged tracked changes'
        )
    if staged_paths:
        return 'validated linked task worktree on {} with {} staged tracked file(s)'.format(
            status.current_worktree.branch or 'DETACHED',
            len(staged_paths),
        )
    return 'validated linked task worktree on {}'.format(
        status.current_worktree.branch or 'DETACHED'
    )


def _staged_preview(staged_paths: tuple[str, ...]) -> str:
    if not staged_paths:
        return ''
    head = list(staged_paths[:_STAGED_PREVIEW_LIMIT])
    if len(staged_paths) > _STAGED_PREVIEW_LIMIT:
        head.append('...')
    return ', '.join(head)


def _staged_tracked_files(root: Path) -> list[str] | None:
    result = execute_process_command(
        ['git', 'diff', '--name-only', '--ignore-cr-at-eol', '--cached'],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
    )
    if command_exit_code(result) != 0:
        return None
    return [line.strip() for line in str(result.stdout or '').splitlines() if line.strip()]


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
