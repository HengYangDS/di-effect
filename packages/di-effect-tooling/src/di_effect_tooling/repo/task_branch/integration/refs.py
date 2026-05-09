"""Integration-branch resolution helpers.

Responsibility: Resolve the authoritative integration ref using local git refs only.
Usage: Import from worktree bootstrap and primary-checkout repair flows.
Boundary: Reads git graph state but does not mutate refs or worktrees directly.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.git.commands.graph import git_has_unique_patch_commits
from di_effect_tooling.git.commands.graph import git_is_ancestor
from di_effect_tooling.git.commands.refs import git_ref_exists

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
    local_ref = f'refs/heads/{branch}'
    remote_tracking_ref = f'refs/remotes/{remote_name}/{branch}'
    local_name = branch
    remote_name_ref = f'{remote_name}/{branch}'
    has_local = git_ref_exists(root, local_ref)
    has_remote = git_ref_exists(root, remote_tracking_ref)
    if has_local and has_remote:
        if git_is_ancestor(root, older=local_name, newer=remote_name_ref):
            return remote_name_ref
        if git_is_ancestor(root, older=remote_name_ref, newer=local_name):
            return local_name
        local_has_unique = git_has_unique_patch_commits(
            root,
            upstream=remote_name_ref,
            head=local_name,
        )
        remote_has_unique = git_has_unique_patch_commits(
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
            f'Integration branch {branch} diverged between local {local_name} and {remote_name_ref}; reconcile in a clean '
            'integration checkout or pass an explicit base ref.'
        )
        raise RuntimeError(message)
    if has_local:
        return local_name
    if has_remote:
        return remote_name_ref
    message = f'Unable to resolve authoritative integration ref for {branch}; expected local {local_name} or {remote_name_ref}.'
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
