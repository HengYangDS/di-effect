"""control-plane git branch helpers.

Responsibility: Resolve and manage git branches for control-plane automation.
Usage: Use normalize_branch_name()/git_current_branch()/git_checkout_branch().
Boundary: Uses git_run() to shell out to git only when called.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Optional

from di_effect_cli.agents.git.run import git_run

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'git_branch_exists',
    'git_checkout_branch',
    'git_current_branch',
    'normalize_branch_name',
]

# ============================================================================
# Public API
# ============================================================================


def normalize_branch_name(value: str) -> str:
    """Normalize a branch name segment for safe git usage.

    Args:
        value (str): Raw branch name segment.

    Returns:
        str: Normalized branch name segment.
    """
    safe = re.sub(r'[^A-Za-z0-9._-]+', '-', value.strip())
    safe = re.sub(r'-{2,}', '-', safe).strip('-')
    return safe or 'work'


def git_current_branch() -> Optional[str]:
    """Return the current git branch name.

    Returns:
        Optional[str]: Current branch name or None when unavailable.
    """
    result = git_run(['rev-parse', '--abbrev-ref', 'HEAD'])
    if not result or result.returncode != 0:
        return None
    value = result.stdout.strip()
    return value or None


def git_branch_exists(branch: str) -> bool:
    """Return True when the branch exists locally.

    Args:
        branch (str): Branch name to check.

    Returns:
        bool: True when the branch exists locally.
    """
    result = git_run(['show-ref', '--verify', '--quiet', 'refs/heads/{0}'.format(branch)])
    return bool(result and result.returncode == 0)


def git_checkout_branch(branch: str) -> bool:
    """Checkout or create the specified branch.

    Args:
        branch (str): Branch name to checkout.

    Returns:
        bool: True when checkout succeeds.
    """
    if git_branch_exists(branch):
        result = git_run(['checkout', branch])
    else:
        result = git_run(['checkout', '-b', branch])
    return bool(result and result.returncode == 0)

