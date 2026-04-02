"""Forbidden remote-branch audit helpers.

Responsibility: Audit local remote-tracking refs for published local-only branch roles.
Usage: Import from local git audit scripts or focused unit tests.
Boundary: Reads local remote-tracking refs only; does not fetch, prune, or delete remotes.
"""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.branch_promotion.evaluator import collect_push_publication_violations
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_PROOF_BRANCH_PREFIX
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_TASK_BRANCH_PREFIX

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ForbiddenRemoteBranchAuditEntry',
    'ForbiddenRemoteBranchAuditResult',
    'audit_forbidden_remote_branches',
]

# ============================================================================
# Types and Constants
# ============================================================================

_REMOTE_REF_PREFIX = 'refs/remotes/'
_RESTRICTED_BRANCH_PUSH_ENV = 'DI_EFFECT_ALLOW_RESTRICTED_BRANCH_PUSH'


class ForbiddenRemoteBranchAuditEntry(NamedTuple):
    """Structured audit row for one forbidden published remote-tracking branch."""

    remote_name: str
    remote_ref: str
    branch_name: str
    branch_head: str
    branch_role: str
    issues: Tuple[str, ...]
    recommended_delete_command: str


class ForbiddenRemoteBranchAuditResult(NamedTuple):
    """Structured audit result for forbidden published remote-tracking branches."""

    remote_name: Optional[str]
    scanned_remote_names: Tuple[str, ...]
    scanned_remote_ref_count: int
    entries: Tuple[ForbiddenRemoteBranchAuditEntry, ...]


# ============================================================================
# Public API
# ============================================================================


def audit_forbidden_remote_branches(
    root: Path,
    *,
    remote_name: Optional[str] = None,
) -> ForbiddenRemoteBranchAuditResult:
    """Audit local remote-tracking refs for forbidden published branch roles."""
    normalized_remote_name = _normalize_remote_name(remote_name)
    remote_refs = _list_remote_tracking_refs(
        root,
        remote_name=normalized_remote_name,
    )
    entries = [
        _build_entry(item)
        for item in remote_refs
        if _classify_branch_role(item.branch_name) is not None
    ]
    entries.sort(key=lambda item: (item.remote_name, item.branch_name))
    return ForbiddenRemoteBranchAuditResult(
        remote_name=normalized_remote_name,
        scanned_remote_names=tuple(sorted({item.remote_name for item in remote_refs})),
        scanned_remote_ref_count=len(remote_refs),
        entries=tuple(entries),
    )


# ============================================================================
# Private Helpers
# ============================================================================


class _RemoteTrackingRef(NamedTuple):
    """Parsed local remote-tracking ref metadata."""

    remote_name: str
    remote_ref: str
    branch_name: str
    branch_head: str


def _normalize_remote_name(value: Optional[str]) -> Optional[str]:
    """Return one stripped remote-name filter."""
    token = str(value or '').strip()
    return token or None


def _list_remote_tracking_refs(
    root: Path,
    *,
    remote_name: Optional[str],
) -> Tuple[_RemoteTrackingRef, ...]:
    """Return parsed remote-tracking refs for one optional remote scope."""
    scope = _REMOTE_REF_PREFIX.rstrip('/')
    if remote_name:
        scope = '{0}/{1}'.format(scope, remote_name)
    result = run_command(
        ['git', 'for-each-ref', '--format=%(refname) %(objectname)', scope],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Unable to list remote-tracking refs for {0}: {1}'.format(
            scope,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    items: List[_RemoteTrackingRef] = []
    for raw_line in str(result.stdout or '').splitlines():
        item = _parse_remote_tracking_ref(raw_line)
        if item is None:
            continue
        items.append(item)
    return tuple(items)


def _parse_remote_tracking_ref(payload: str) -> Optional[_RemoteTrackingRef]:
    """Parse one ``git for-each-ref`` row into structured remote metadata."""
    raw_line = str(payload or '').strip()
    if not raw_line:
        return None
    parts = raw_line.split(maxsplit=1)
    refname = parts[0].strip()
    branch_head = parts[1].strip() if len(parts) > 1 else ''
    if not refname.startswith(_REMOTE_REF_PREFIX):
        return None
    remainder = refname[len(_REMOTE_REF_PREFIX) :]
    if '/' not in remainder:
        return None
    remote_name, branch_name = remainder.split('/', 1)
    remote_name = remote_name.strip()
    branch_name = branch_name.strip()
    if not remote_name or not branch_name:
        return None
    return _RemoteTrackingRef(
        remote_name=remote_name,
        remote_ref=refname,
        branch_name=branch_name,
        branch_head=branch_head,
    )


def _build_entry(item: _RemoteTrackingRef) -> ForbiddenRemoteBranchAuditEntry:
    """Return one forbidden remote-branch audit row."""
    branch_role = _classify_branch_role(item.branch_name)
    if branch_role is None:
        raise RuntimeError('Expected one forbidden local-only branch role.')
    issues = collect_push_publication_violations(
        local_branch='',
        remote_branch=item.branch_name,
        restricted_branch_push_env=_RESTRICTED_BRANCH_PUSH_ENV,
    )
    if not issues:
        issues = (
            'Remote branch {0} publishes one local-only {1} branch role.'.format(
                item.branch_name,
                branch_role,
            ),
        )
    return ForbiddenRemoteBranchAuditEntry(
        remote_name=item.remote_name,
        remote_ref=item.remote_ref,
        branch_name=item.branch_name,
        branch_head=item.branch_head,
        branch_role=branch_role,
        issues=tuple(issues),
        recommended_delete_command='git push {0} --delete {1}'.format(
            item.remote_name,
            item.branch_name,
        ),
    )


def _classify_branch_role(branch_name: str) -> Optional[str]:
    """Return the forbidden branch role label for one remote branch name."""
    if _has_branch_prefix(branch_name, BRANCH_PROMOTION_TASK_BRANCH_PREFIX):
        return 'task'
    if _has_branch_prefix(branch_name, BRANCH_PROMOTION_PROOF_BRANCH_PREFIX):
        return 'integration'
    return None


def _has_branch_prefix(branch_name: str, prefix: str) -> bool:
    """Return whether the branch uses one non-empty role prefix with a suffix."""
    token = str(branch_name or '').strip()
    return bool(prefix) and token.startswith(prefix) and len(token) > len(prefix)
