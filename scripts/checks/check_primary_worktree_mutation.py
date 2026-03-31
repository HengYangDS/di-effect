"""Reject tracked commit mutations from the primary checkout.

Responsibility: Keep implementation commits inside linked task worktrees.
Usage: Run directly or via the local git pre-commit/prepare-commit-msg hooks.
Boundary: Reads git worktree state and staged index scope only; never mutates repo state.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Mapping
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CHECK_TITLE = 'Primary worktree commit isolation'
_CI_ENV_NAMES = ('GITLAB_CI', 'GITHUB_ACTIONS', 'CI')
_STAGED_PREVIEW_LIMIT = 5
_BOOTSTRAP_COMMAND = (
    'python -m scripts.git.create_task_worktree <task-id> --ide-apply --open-pycharm'
)
_INTEGRATE_COMMAND = 'python -m scripts.git.integrate_task_branch <task-branch> [--promote-master]'
_HANDOFF_COMMAND = 'python -m scripts.git.handoff_primary_worktree'


class CheckResult(NamedTuple):
    """Structured outcome for primary-worktree mutation isolation."""

    status: str
    detail: str = ''
    rows: tuple = ()
    issues: tuple = ()


# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check that tracked repo changes are not committed from the primary checkout.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the primary-worktree mutation check."""
    args = SimpleNamespace()
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(root=repo_root(), env=os.environ)


# ============================================================================
# Helpers
# ============================================================================


def _run(*, root: Path, env: Mapping[str, str]) -> int:
    """Run one primary-worktree mutation evaluation cycle."""
    result = _evaluate(root=root, env=env)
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
            'Keep the primary checkout on dev for coordination only. '
            'Create or reuse a linked task worktree for implementation, use `{0}` to replay a '
            'finished task branch through the dedicated integration worktree, or use `{1}` when '
            'dirty primary scope must be handed off first.'
        ).format(_INTEGRATE_COMMAND, _HANDOFF_COMMAND),
    )
    return 1


def _evaluate(*, root: Path, env: Mapping[str, str]) -> CheckResult:
    """Return one structured check result for the current checkout context."""
    if _is_hosted_ci(env):
        return CheckResult(
            status='skip',
            detail='hosted CI checkouts are ephemeral and do not use the local primary-worktree mutation invariant',
        )
    try:
        status = evaluate_primary_worktree_branch(root, current_root=root)
    except RuntimeError as exc:
        return CheckResult(status='fail', issues=(str(exc),))
    staged_paths = _staged_tracked_files(root)
    if staged_paths is None:
        return CheckResult(
            status='fail',
            rows=_status_rows(status, ()),
            issues=('Unable to determine staged tracked files from the git index.',),
        )
    staged = tuple(staged_paths)
    if not status.primary_matches_expected:
        return CheckResult(
            status='fail',
            rows=_status_rows(status, staged),
            issues=_drift_issues(status),
        )
    if not status.primary_is_current:
        return CheckResult(status='pass', detail=_pass_detail(status, staged))
    if not staged:
        return CheckResult(status='pass', detail=_pass_detail(status, staged))
    return CheckResult(
        status='fail',
        rows=_status_rows(status, staged),
        issues=_mutation_issues(status, staged),
    )


def _is_hosted_ci(env: Mapping[str, str]) -> bool:
    """Return whether the check runs inside a hosted CI checkout."""
    for name in _CI_ENV_NAMES:
        token = str(env.get(name, '') or '').strip().lower()
        if token and token not in {'0', 'false', 'no', 'off'}:
            return True
    return False


def _status_rows(status: PrimaryWorktreeStatus, staged_paths: Tuple[str, ...]) -> tuple:
    """Return stable report rows for one status payload."""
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


def _drift_issues(status: PrimaryWorktreeStatus) -> Tuple[str, ...]:
    """Return failure issues when branch drift blocks mutation evaluation."""
    issues = [
        'Primary checkout must remain on {0} before commit-isolation checks can pass.'.format(
            status.expected_branch
        ),
        (
            'Run `python -m scripts.checks.check_primary_worktree_branch --repair` '
            'from a clean checkout first.'
        ),
    ]
    if status.primary_is_dirty:
        issues.append(
            'Primary checkout is dirty, so branch repair is blocked until those edits are resolved.'
        )
        issues.append(
            'Use `{0}` to preserve the dirty scope in a linked task worktree before branch repair.'.format(
                _HANDOFF_COMMAND
            )
        )
    return tuple(issues)


def _mutation_issues(
    status: PrimaryWorktreeStatus,
    staged_paths: Tuple[str, ...],
) -> Tuple[str, ...]:
    """Return failure issues when tracked changes are staged in the primary checkout."""
    preview = _staged_preview(staged_paths)
    issues = [
        'Refusing to commit tracked repo changes from the primary checkout.',
        'Primary checkout {0} is reserved for coordination and shared runtime state on {1}.'.format(
            status.primary_worktree.path.as_posix(),
            status.expected_branch,
        ),
        'Create or reuse a linked task worktree first: `{0}`'.format(_BOOTSTRAP_COMMAND),
        'For finished task branches, replay integration through the dedicated integration worktree: `{0}`'.format(
            _INTEGRATE_COMMAND
        ),
    ]
    if preview:
        issues.append(
            'Move the staged scope into the task worktree before committing: {0}.'.format(preview)
        )
    return tuple(issues)


def _pass_detail(status: PrimaryWorktreeStatus, staged_paths: Tuple[str, ...]) -> str:
    """Return human-readable success detail for one passing status."""
    if status.primary_is_current:
        return 'validated primary checkout on {0} with no staged tracked changes'.format(
            status.expected_branch
        )
    if staged_paths:
        return 'validated linked task worktree on {0} with {1} staged tracked file(s)'.format(
            status.current_worktree.branch or 'DETACHED',
            len(staged_paths),
        )
    return 'validated linked task worktree on {0}'.format(
        status.current_worktree.branch or 'DETACHED'
    )


def _staged_preview(staged_paths: Tuple[str, ...]) -> str:
    """Return one short staged-file preview."""
    if not staged_paths:
        return ''
    head = list(staged_paths[:_STAGED_PREVIEW_LIMIT])
    if len(staged_paths) > _STAGED_PREVIEW_LIMIT:
        head.append('...')
    return ', '.join(head)


def _staged_tracked_files(root: Path) -> Optional[List[str]]:
    """Return staged tracked file paths from the git index."""
    result = run_command(
        ['git', 'diff', '--name-only', '--ignore-cr-at-eol', '--cached'],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        return None
    return [line.strip() for line in str(result.stdout or '').splitlines() if line.strip()]


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
