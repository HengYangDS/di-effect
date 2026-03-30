"""Integration-branch resolution helpers.

Responsibility: Resolve the authoritative integration ref using local git refs only.
Usage: Import from worktree bootstrap and primary-checkout repair flows.
Boundary: Reads git graph state but does not mutate refs or worktrees directly.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.git.commands import git_ref_exists
from di_effect_tooling.process.commands import run_command

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_integration_checkout_args',
    'resolve_authoritative_integration_ref',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_authoritative_integration_ref(
    root: Path,
    *,
    branch_name: str,
    remote_name: str = 'origin',
) -> str:
    """Return the safest authoritative ref for one integration branch.

    Preference order:
    1. If only one of local or remote-tracking refs exists, use that ref.
    1. If one ref is an ancestor of the other, use the newer descendant ref.
    1. If ancestry diverges but one side has only patch-equivalent commits, use the side with
       unique effective commits.
    1. If both sides carry unique commits, fail closed and require explicit reconciliation.
    """
    branch = str(branch_name or '').strip()
    if not branch:
        raise RuntimeError('Integration branch name is required.')
    local_ref = 'refs/heads/{0}'.format(branch)
    remote_tracking_ref = 'refs/remotes/{0}/{1}'.format(remote_name, branch)
    local_name = branch
    remote_name_ref = '{0}/{1}'.format(remote_name, branch)
    has_local = git_ref_exists(root, local_ref)
    has_remote = git_ref_exists(root, remote_tracking_ref)
    if has_local and has_remote:
        if _is_ancestor(root, local_name, remote_name_ref):
            return remote_name_ref
        if _is_ancestor(root, remote_name_ref, local_name):
            return local_name
        local_has_unique = _has_unique_patch_commits(
            root,
            upstream=remote_name_ref,
            head=local_name,
        )
        remote_has_unique = _has_unique_patch_commits(
            root,
            upstream=local_name,
            head=remote_name_ref,
        )
        if not local_has_unique and remote_has_unique:
            return remote_name_ref
        if local_has_unique and not remote_has_unique:
            return local_name
        if not local_has_unique and not remote_has_unique:
            return remote_name_ref
        message = (
            'Integration branch {0} diverged between local {1} and {2}; reconcile in a clean '
            'integration checkout or pass an explicit base ref.'
        ).format(
            branch,
            local_name,
            remote_name_ref,
        )
        raise RuntimeError(message)
    if has_local:
        return local_name
    if has_remote:
        return remote_name_ref
    message = 'Unable to resolve authoritative integration ref for {0}; expected local {1} or {2}.'.format(
        branch,
        local_name,
        remote_name_ref,
    )
    raise RuntimeError(message)


def build_integration_checkout_args(
    root: Path,
    *,
    branch_name: str,
    remote_name: str = 'origin',
) -> list:
    """Return checkout args that restore the authoritative integration branch."""
    authoritative_ref = resolve_authoritative_integration_ref(
        root,
        branch_name=branch_name,
        remote_name=remote_name,
    )
    if authoritative_ref == branch_name:
        return ['checkout', branch_name]
    return ['checkout', '-B', branch_name, authoritative_ref]


def _is_ancestor(root: Path, older: str, newer: str) -> bool:
    """Return whether one ref is an ancestor of another."""
    result = run_command(
        ['git', 'merge-base', '--is-ancestor', older, newer],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode == 0:
        return True
    if result.returncode == 1:
        return False
    detail = str(result.stderr or result.stdout or '').strip()
    message = 'Failed to compare integration refs {0} and {1}: {2}'.format(
        older,
        newer,
        detail or 'unknown git merge-base error',
    )
    raise RuntimeError(message)


def _has_unique_patch_commits(root: Path, *, upstream: str, head: str) -> bool:
    """Return whether `head` contains non-equivalent commits vs `upstream`."""
    result = run_command(
        ['git', 'cherry', upstream, head],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to compare patch equivalence for {0} and {1}: {2}'.format(
            upstream,
            head,
            detail or 'unknown git cherry error',
        )
        raise RuntimeError(message)
    for raw_line in str(result.stdout or '').splitlines():
        if raw_line.lstrip().startswith('+'):
            return True
    return False
