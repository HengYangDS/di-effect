#!/usr/bin/env python
"""Private pre-push scope-resolution helpers.

Responsibility: centralize git-range derivation and CI-template relevance checks for pre-push.
Usage: imported only by the sibling pre-push entrypoint.
Boundary: local git subprocess capture and in-memory scope evaluation only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_diff_names(
    root: Path,
    revision_range: str,
    *,
    git_executable: Callable[[], str],
    run_capture: Callable[..., Tuple[int, str, str]],
) -> Optional[Set[str]]:
    """Return changed file names for one revision range."""
    code, stdout, _stderr = run_capture(
        [git_executable(), 'diff', '--name-only', revision_range],
        cwd=root,
    )
    if code != 0:
        return None
    changed: Set[str] = set()
    for rel in stdout.splitlines():
        token = rel.strip().replace('\\', '/')
        if token:
            changed.add(token)
    return changed


def _resolve_remote_default_head(
    root: Path,
    *,
    git_executable: Callable[[], str],
    run_capture: Callable[..., Tuple[int, str, str]],
) -> Optional[str]:
    """Return the symbolic remote default head ref when available."""
    code, stdout, _stderr = run_capture(
        [git_executable(), 'symbolic-ref', 'refs/remotes/origin/HEAD'],
        cwd=root,
    )
    if code != 0:
        return None
    ref = stdout.strip()
    return ref or None


def _resolve_new_branch_changed_files(
    root: Path,
    local_sha: str,
    *,
    git_executable: Callable[[], str],
    run_capture: Callable[..., Tuple[int, str, str]],
) -> Optional[Set[str]]:
    """Derive changed files for a new-branch push using the remote default merge-base."""
    default_ref = _resolve_remote_default_head(
        root,
        git_executable=git_executable,
        run_capture=run_capture,
    )
    if not default_ref:
        return None
    merge_base = ''
    for command in (
        [git_executable(), 'merge-base', '--fork-point', default_ref, local_sha],
        [git_executable(), 'merge-base', default_ref, local_sha],
    ):
        code, stdout, _stderr = run_capture(command, cwd=root)
        if code == 0 and stdout.strip():
            merge_base = stdout.strip()
            break
    if not merge_base:
        return None
    return _collect_diff_names(
        root,
        '{0}..{1}'.format(merge_base, local_sha),
        git_executable=git_executable,
        run_capture=run_capture,
    )


def _collect_push_changed_files(
    root: Path,
    stdin_payload: str,
    *,
    git_executable: Callable[[], str],
    run_capture: Callable[..., Tuple[int, str, str]],
    zero_git_sha: str,
    stdin_ref_field_count: int,
) -> Optional[Set[str]]:
    """Collect changed files for refs being pushed; return None when unknown."""
    payload = stdin_payload.strip()
    if not payload:
        return None
    changed: Set[str] = set()
    for raw_line in payload.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) < stdin_ref_field_count:
            return None
        local_sha = parts[1].strip()
        remote_sha = parts[3].strip()
        if local_sha == zero_git_sha:
            continue
        if remote_sha == zero_git_sha:
            derived = _resolve_new_branch_changed_files(
                root,
                local_sha,
                git_executable=git_executable,
                run_capture=run_capture,
            )
            if derived is None:
                return None
            changed.update(derived)
            continue
        derived = _collect_diff_names(
            root,
            f'{remote_sha}..{local_sha}',
            git_executable=git_executable,
            run_capture=run_capture,
        )
        if derived is None:
            return None
        changed.update(derived)
    return changed


def _requires_ci_template_checks(
    changed_files: Optional[Set[str]],
    *,
    scope_paths: Set[str],
    scope_prefixes: Sequence[str],
) -> bool:
    """Return whether CI template checks are relevant for one push payload."""
    if changed_files is None:
        return True
    for rel in changed_files:
        if rel in scope_paths:
            return True
        if any(rel.startswith(prefix) for prefix in scope_prefixes):
            return True
    return False
