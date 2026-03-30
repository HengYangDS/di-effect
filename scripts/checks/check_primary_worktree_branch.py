"""Enforce that the primary worktree stays on the canonical integration branch.

Responsibility: Validate or repair the local primary checkout branch invariant.
Usage: Run directly, via git hooks, or through the shared run_policy lane.
Boundary: May mutate git state only when ``--repair`` is requested.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace
from typing import Mapping
from typing import NamedTuple
from typing import Optional

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch
from di_effect_tooling.repo.worktree_runtime import repair_primary_worktree_branch

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CHECK_TITLE = 'Primary worktree branch'
_CI_ENV_NAMES = ('GITLAB_CI', 'GITHUB_ACTIONS', 'CI')
_HANDOFF_COMMAND = 'python -m scripts.git.handoff_primary_worktree'


class CheckResult(NamedTuple):
    """Structured outcome for primary-worktree validation."""

    status: str
    detail: str = ''
    rows: tuple = ()
    issues: tuple = ()


# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check that the primary worktree stays on the canonical integration branch.',
    add_completion=False,
)

_REPAIR_OPTION = typer.Option(
    False,
    '--repair',
    help='Repair the primary worktree back to the canonical integration branch when safe.',
)
_EXPECTED_BRANCH_OPTION = typer.Option(
    None,
    '--expected-branch',
    help='Override the expected primary-worktree branch (default: first integration branch).',
)


@app.command()
def run(
    ctx: typer.Context,
    repair: bool = _REPAIR_OPTION,
    expected_branch: Optional[str] = _EXPECTED_BRANCH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the primary-worktree branch check."""
    args = SimpleNamespace(repair=repair, expected_branch=expected_branch)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args, root=repo_root(), env=os.environ)


# ============================================================================
# Helpers
# ============================================================================


def _run(
    args: SimpleNamespace,
    *,
    root: Path,
    env: Mapping[str, str],
) -> int:
    """Run one primary-worktree evaluation/repair cycle."""
    result = _evaluate_or_repair(
        root=root,
        env=env,
        repair=bool(getattr(args, 'repair', False)),
        expected_branch=str(getattr(args, 'expected_branch', '') or '').strip() or None,
    )
    if result.status == 'skip':
        emit_check_skip(CHECK_TITLE, reason=result.detail)
        return 0
    if result.status == 'pass':
        emit_check_success(CHECK_TITLE, detail=result.detail)
        return 0
    emit_check_failure_report(
        CHECK_TITLE,
        rows=result.rows,
        issues=result.issues,
        hint=(
            'Keep the primary checkout on dev, move implementation branches into dedicated '
            'worktrees, use `{0}` to preserve dirty primary scope into a linked task worktree, '
            'or run --repair when the primary checkout is already clean.'
        ).format(_HANDOFF_COMMAND),
    )
    return 1


def _evaluate_or_repair(
    *,
    root: Path,
    env: Mapping[str, str],
    repair: bool,
    expected_branch: Optional[str],
) -> CheckResult:
    """Return one structured check result for the current checkout context."""
    if _is_hosted_ci(env):
        return CheckResult(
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
        return CheckResult(status='fail', issues=(str(exc),))
    if status.primary_matches_expected:
        return CheckResult(status='pass', detail=_pass_detail(status, repaired=False))
    if repair:
        try:
            repaired = repair_primary_worktree_branch(
                root,
                current_root=root,
                expected_branch=status.expected_branch,
            )
        except RuntimeError as exc:
            return CheckResult(
                status='fail',
                rows=_status_rows(status),
                issues=(str(exc),),
            )
        return CheckResult(status='pass', detail=_pass_detail(repaired, repaired=True))
    return CheckResult(
        status='fail',
        rows=_status_rows(status),
        issues=_status_issues(status),
    )


def _is_hosted_ci(env: Mapping[str, str]) -> bool:
    """Return whether the check runs inside a hosted CI checkout."""
    for name in _CI_ENV_NAMES:
        token = str(env.get(name, '') or '').strip().lower()
        if token and token not in {'0', 'false', 'no', 'off'}:
            return True
    return False


def _status_rows(status: PrimaryWorktreeStatus) -> tuple:
    """Return stable report rows for one status payload."""
    return (
        ('Current checkout', status.current_worktree.path.as_posix()),
        ('Current branch', status.current_worktree.branch or 'DETACHED'),
        ('Primary worktree', status.primary_worktree.path.as_posix()),
        ('Primary branch', status.primary_worktree.branch or 'DETACHED'),
        ('Expected branch', status.expected_branch),
        ('Primary dirty', 'yes' if status.primary_is_dirty else 'no'),
    )


def _status_issues(status: PrimaryWorktreeStatus) -> tuple:
    """Return stable failure issues for one status payload."""
    primary_branch = status.primary_worktree.branch or 'DETACHED'
    issues = [
        'Primary worktree drifted from {0} to {1}.'.format(
            status.expected_branch,
            primary_branch,
        ),
    ]
    if status.primary_is_current:
        issues.append(
            'This checkout is the primary worktree. Task branches must live in dedicated worktrees.'
        )
    else:
        issues.append(
            'A linked task worktree is active, but the primary checkout is no longer pinned to {0}.'.format(
                status.expected_branch
            )
        )
    if status.primary_is_dirty:
        issues.append(
            'Primary worktree has uncommitted changes, so auto-repair is blocked to preserve edits.'
        )
        issues.append(
            'Use `{0}` to move the dirty scope into a linked task worktree before repair.'.format(
                _HANDOFF_COMMAND
            )
        )
    return tuple(issues)


def _pass_detail(status: PrimaryWorktreeStatus, *, repaired: bool) -> str:
    """Return human-readable success detail for one passing status."""
    prefix = 'repaired' if repaired else 'validated'
    if status.primary_is_current:
        return '{0} primary checkout on {1}'.format(prefix, status.expected_branch)
    return '{0} primary checkout on {1} while current worktree stays on {2}'.format(
        prefix,
        status.expected_branch,
        status.current_worktree.branch or 'DETACHED',
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
