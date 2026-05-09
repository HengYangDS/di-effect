"""Control-plane git branch helpers.

Responsibility: Resolve and manage git branches for control-plane automation.
Usage: Use normalize_branch_name()/git_current_branch()/git_checkout_branch().
Boundary: Uses git_run() to shell out to git only when called.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Optional

from di_effect_cli.control_plane.git.run import git_run
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout

# ============================================================================
# Public API
# ============================================================================


def normalize_branch_name(value: str) -> str:
    """Normalize a branch name segment for safe git usage."""
    safe = re.sub(r'[^A-Za-z0-9._-]+', '-', value.strip())
    safe = re.sub(r'-{2,}', '-', safe).strip('-')
    return safe or 'work'


def git_current_branch(*, cwd: Optional[object] = None) -> Optional[str]:
    """Return the current git branch name."""
    result = git_run(['rev-parse', '--abbrev-ref', 'HEAD'], cwd=cwd)
    if result is None or not command_ok(result):
        return None
    value = command_stdout(result).strip()
    return value or None


def git_head_sha(*, cwd: Optional[object] = None, short: bool = False) -> Optional[str]:
    """Return the current HEAD commit SHA for a checkout."""
    args = ['rev-parse']
    if short:
        args.append('--short')
    args.append('HEAD')
    result = git_run(args, cwd=cwd)
    if result is None or not command_ok(result):
        return None
    value = command_stdout(result).strip()
    return value or None


def git_branch_exists(branch: str, *, cwd: Optional[object] = None) -> bool:
    """Return True when the branch exists locally."""
    result = git_run(
        ['show-ref', '--verify', '--quiet', f'refs/heads/{branch}'],
        cwd=cwd,
    )
    return bool(result and command_ok(result))


def git_checkout_branch(branch: str, *, cwd: Optional[object] = None) -> bool:
    """Checkout or create the specified branch."""
    if git_branch_exists(branch, cwd=cwd):
        result = git_run(['checkout', branch], cwd=cwd)
    else:
        result = git_run(['checkout', '-b', branch], cwd=cwd)
    return bool(result and command_ok(result))
