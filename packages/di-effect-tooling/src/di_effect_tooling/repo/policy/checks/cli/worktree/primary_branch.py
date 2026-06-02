"""Primary-worktree branch CLI.

Responsibility: validate or repair the local primary checkout branch invariant.
Usage: invoke via `di-effect repo check worktree primary-branch`.
Boundary: may mutate git state only when `--repair` is requested.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated

from di_effect_tooling.cli.reporting.checks.result.status import StatusCheckResult
from di_effect_tooling.cli.reporting.checks.result.status import run_status_check
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.env.hosted_ci import is_hosted_ci_environment
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_str
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.task_worktree.primary.repair import repair_primary_worktree_branch
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Primary worktree branch'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.worktree.primary-branch')
_HANDOFF_COMMAND = build_command_plane_tool_text('repo.task-worktree.handoff-primary')
CHECK_HINT = (
    'Keep the primary checkout on dev, move implementation branches into dedicated '
    f'worktrees, use `{_HANDOFF_COMMAND}` to preserve dirty primary scope, '
    'or run --repair from an already clean primary checkout.'
)
_EXPLICIT_OPTIONS = {
    'repair': ('--repair',),
    'expected_branch': ('--expected-branch',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Check that the primary worktree stays on the canonical integration branch.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    *,
    repair: Annotated[
        bool,
        cyclopts.Parameter(
            name='--repair',
            negative=False,
            help='Repair the primary worktree back to the canonical integration branch when safe.',
            show_default=False,
        ),
    ] = False,
    expected_branch: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--expected-branch',
            help='Override the expected primary-worktree branch (default: first integration branch).',
            show_default=False,
        ),
    ] = None,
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
    """Run the primary-worktree branch check."""
    args = prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    return run(args)


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the primary-worktree branch check from a prepared namespace."""
    return _run_primary_worktree_branch_check(args, root=repo_root(), env=os.environ)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_primary_worktree_branch_check(
    args: object,
    *,
    root: Path,
    env: Mapping[str, str],
) -> int:
    return run_status_check(
        CHECK_TITLE,
        _evaluate_or_repair,
        root=root,
        env=env,
        repair=namespace_bool(args, 'repair'),
        expected_branch=namespace_optional_str(args, 'expected_branch'),
        hint=CHECK_HINT,
    )


def _evaluate_or_repair(
    *,
    root: Path,
    env: Mapping[str, str],
    repair: bool,
    expected_branch: str | None,
) -> StatusCheckResult:
    if is_hosted_ci_environment(env):
        return StatusCheckResult(
            status='skip',
            detail='hosted CI checkouts are ephemeral and do not use the local primary-worktree invariant',
        )
    try:
        status = evaluate_primary_worktree_branch(
            root,
            current_root=root,
            expected_branch=expected_branch,
        )
    except RuntimeError as exc:
        return StatusCheckResult(status='fail', issues=(str(exc),))
    if status.primary_matches_expected:
        return StatusCheckResult(status='pass', detail=_pass_detail(status, repaired=False))
    if repair:
        try:
            repaired = repair_primary_worktree_branch(
                root,
                current_root=root,
                expected_branch=status.expected_branch,
            )
        except RuntimeError as exc:
            return StatusCheckResult(
                status='fail',
                rows=_status_rows(status),
                issues=(str(exc),),
            )
        return StatusCheckResult(status='pass', detail=_pass_detail(repaired, repaired=True))
    return StatusCheckResult(
        status='fail',
        rows=_status_rows(status),
        issues=_status_issues(status),
    )


def _status_rows(status: PrimaryWorktreeStatus) -> tuple:
    return (
        ('Current checkout', status.current_worktree.path.as_posix()),
        ('Current branch', status.current_worktree.branch or 'DETACHED'),
        ('Primary worktree', status.primary_worktree.path.as_posix()),
        ('Primary branch', status.primary_worktree.branch or 'DETACHED'),
        ('Expected branch', status.expected_branch),
        ('Primary dirty', 'yes' if status.primary_is_dirty else 'no'),
    )


def _status_issues(status: PrimaryWorktreeStatus) -> tuple:
    primary_branch = status.primary_worktree.branch or 'DETACHED'
    issues = [
        f'Primary worktree drifted from {status.expected_branch} to {primary_branch}.',
    ]
    if status.primary_is_current:
        issues.append(
            'This checkout is the primary worktree. Task branches must live in dedicated worktrees.'
        )
    else:
        issues.append(
            f'A linked task worktree is active, but the primary checkout is no longer pinned to {status.expected_branch}.'
        )
    if status.primary_is_dirty:
        issues.append(
            'Primary worktree has uncommitted changes, so auto-repair is blocked to preserve edits.'
        )
        issues.append(
            f'Use `{_HANDOFF_COMMAND}` to move the dirty scope into a linked task worktree before repair.'
        )
    return tuple(issues)


def _pass_detail(status: PrimaryWorktreeStatus, *, repaired: bool) -> str:
    prefix = 'repaired' if repaired else 'validated'
    if status.primary_is_current:
        return f'{prefix} primary checkout on {status.expected_branch}'
    return '{} primary checkout on {} while current worktree stays on {}'.format(
        prefix,
        status.expected_branch,
        status.current_worktree.branch or 'DETACHED',
    )


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
