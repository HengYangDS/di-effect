"""Control-plane checkout/worktree metadata helpers.

Responsibility: Describe the current checkout so claims and heartbeats stay worktree-aware.
Usage: Call current_checkout_metadata() when recording claim or presence state.
Boundary: Reads local checkout state only; no mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Any
from typing import Dict

from di_effect_cli.agents.git.branches import git_current_branch
from di_effect_cli.agents.io.paths import get_paths
from di_effect_tooling.repo.worktree_runtime import primary_integration_branch

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'current_checkout_metadata',
    'normalize_worktree_root',
    'same_worktree_root',
]

# ============================================================================
# Public API
# ============================================================================


def current_checkout_metadata() -> Dict[str, Any]:
    """Return metadata for the current checkout root used by the control-plane.

    Returns:
        Dict[str, Any]: Checkout root, branch, kind, and primary-branch expectation metadata.
    """
    paths = get_paths()
    root = getattr(paths, 'checkout_root', paths.root)
    state_root = getattr(paths, 'state_root', root)
    branch = str(git_current_branch() or '').strip()
    checkout_kind = 'primary' if same_worktree_root(root, state_root) else 'linked'
    return {
        'checkout_root': root.as_posix(),
        'checkout_branch': branch,
        'checkout_kind': checkout_kind,
        'primary_root': state_root.as_posix(),
        'primary_expected_branch': primary_integration_branch(),
        # Compatibility aliases for older claim/presence readers.
        'worktree_root': root.as_posix(),
        'branch': branch,
        'checkout_role': checkout_kind,
        'expected_primary_branch': primary_integration_branch(),
    }


def normalize_worktree_root(value: Any) -> str:
    """Normalize one checkout path for comparison.

    Args:
        value (Any): Candidate checkout-root value.

    Returns:
        str: Normalized absolute path token suitable for equality checks.
    """
    token = str(value or '').strip()
    if not token:
        return ''
    return os.path.normcase(str(Path(token).resolve()))


def same_worktree_root(left: Any, right: Any) -> bool:
    """Return whether two checkout-root candidates refer to the same location.

    Args:
        left (Any): Left checkout-root candidate.
        right (Any): Right checkout-root candidate.

    Returns:
        bool: True when both values resolve to the same normalized checkout root.
    """
    left_token = normalize_worktree_root(left)
    right_token = normalize_worktree_root(right)
    return bool(left_token and right_token and left_token == right_token)
