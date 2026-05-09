"""Control-plane checkout/worktree metadata helpers.

Responsibility: describe the current checkout so leases and heartbeats stay worktree-aware.
Usage: call `current_checkout_metadata()` when recording lease or presence state.
Boundary: checkout metadata shaping and single-writer checks only; root comparison lives nearby.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

from di_effect_cli.control_plane.git.branches import git_current_branch
from di_effect_cli.control_plane.git.branches import git_head_sha
from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_tooling.repo.branch_promotion.policy import primary_integration_branch
from di_effect_tooling.repo.control_plane.checkout import checkout_metadata_payload
from di_effect_tooling.repo.control_plane.checkout import same_worktree_root
from di_effect_tooling.repo.control_plane.runtime.sessions import (
    describe_shared_checkout_session_conflict,
)

# ============================================================================
# Types and Constants
# ============================================================================

_MISSING = object()

# ============================================================================
# Public API
# ============================================================================


def checkout_single_writer_error(current_root: object = None) -> str:
    """Return a single-writer isolation error for one checkout root."""
    return describe_shared_checkout_session_conflict(_checkout_root_path(current_root))


def require_checkout_single_writer(current_root: object = None) -> None:
    """Raise when concurrent agent sessions share one checkout root."""
    session_error = checkout_single_writer_error(current_root)
    if session_error:
        raise RuntimeError(session_error)


def current_checkout_metadata() -> Dict[str, object]:
    """Return metadata for the current checkout root used by the control-plane."""
    paths = get_paths()
    root = getattr(paths, 'checkout_root', paths.root)
    state_root = getattr(paths, 'state_root', root)
    branch = str(git_current_branch(cwd=root) or '').strip()
    head_sha = str(git_head_sha(cwd=root) or '').strip()
    checkout_kind = 'primary' if same_worktree_root(root, state_root) else 'linked'
    return checkout_metadata_payload(
        checkout_root=root,
        checkout_branch=branch,
        checkout_head_sha=head_sha,
        checkout_kind=checkout_kind,
        primary_root=state_root,
        primary_expected_branch=primary_integration_branch(),
    )


def binding_checkout_metadata(binding: object) -> Dict[str, object]:
    """Return canonical checkout metadata for one task-worktree binding."""
    return checkout_metadata_payload(
        checkout_root=getattr(binding, 'current_root', ''),
        checkout_branch=getattr(binding, 'current_branch', ''),
        checkout_kind=getattr(binding, 'current_checkout_kind', ''),
        primary_root=getattr(binding, 'primary_root', ''),
        primary_expected_branch=getattr(binding, 'primary_expected_branch', ''),
        primary_matches_expected=getattr(
            binding,
            'primary_matches_expected',
            _MISSING,
        ),
        expected_checkout_root=getattr(
            binding,
            'expected_task_worktree_path',
            _MISSING,
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _checkout_root_path(current_root: object = None) -> Path:
    """Resolve one checkout-root candidate to an absolute path."""
    root = get_paths().root if current_root is None else current_root
    try:
        return Path(str(root)).resolve()
    except OSError:
        return Path(str(root)).absolute()
