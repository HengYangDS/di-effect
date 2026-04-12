"""Dirty worktree handoff helpers.

Responsibility: Transfer dirty checkout state into a clean linked task worktree safely.
Usage: Import from recovery scripts that evacuate dirty primary or task worktrees.
Boundary: Applies tracked diffs, copies untracked files, and optionally cleans or retires the source checkout after transfer.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
import shutil
import subprocess
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_tooling.git.commands import git_is_dirty
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.task_worktree import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree import ensure_task_worktree
from di_effect_tooling.repo.task_worktree_retirement import TaskWorktreeRetirementResult
from di_effect_tooling.repo.task_worktree_retirement import retire_task_worktree
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch
from di_effect_tooling.repo.worktree_runtime import list_git_worktrees
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name
from di_effect_tooling.repo.worktree_runtime import repair_primary_worktree_branch

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DirtyWorktreeHandoffResult',
    'DirtyWorktreeScope',
    'collect_dirty_worktree_scope',
    'handoff_dirty_task_worktree',
    'handoff_primary_dirty_worktree',
]

# ============================================================================
# Public API
# ============================================================================

_HANDOFF_SUFFIX_PATTERN = re.compile(r'(?:-handoff-\d{8}-\d{6})+$')


class DirtyWorktreeScope(NamedTuple):
    """Captured dirty-scope payload for one checkout."""

    staged_patch: str
    unstaged_patch: str
    tracked_paths: Tuple[str, ...]
    untracked_paths: Tuple[str, ...]

    @property
    def has_changes(self) -> bool:
        """Return whether the scope contains any tracked or untracked changes."""
        return bool(
            self.staged_patch or self.unstaged_patch or self.tracked_paths or self.untracked_paths
        )


class DirtyWorktreeHandoffResult(NamedTuple):
    """Structured result for one primary dirty-worktree handoff."""

    source_status: PrimaryWorktreeStatus
    task_branch: str
    worktree_path: Path
    bootstrap: TaskWorktreeBootstrapResult
    scope: DirtyWorktreeScope
    dropped_from_source: bool
    primary_repaired: bool


def collect_dirty_worktree_scope(root: Path) -> DirtyWorktreeScope:
    """Capture staged, unstaged, and untracked changes for one checkout."""
    staged_patch = _git_text(root, ['diff', '--binary', '--cached', '--'])
    unstaged_patch = _git_text(root, ['diff', '--binary', '--'])
    tracked_paths = _combine_paths(
        _git_lines(root, ['diff', '--name-only', '--find-renames', '--cached', '--']),
        _git_lines(root, ['diff', '--name-only', '--find-renames', '--']),
    )
    untracked_paths = tuple(_git_lines(root, ['ls-files', '--others', '--exclude-standard', '--']))
    return DirtyWorktreeScope(
        staged_patch=staged_patch,
        unstaged_patch=unstaged_patch,
        tracked_paths=tracked_paths,
        untracked_paths=untracked_paths,
    )


def handoff_primary_dirty_worktree(
    root: Path,
    *,
    current_root: Optional[Path] = None,
    branch_name: Optional[object] = None,
    target_path: Optional[Path] = None,
    base_ref: Optional[str] = None,
    expected_primary_branch: Optional[str] = None,
    drop_source: bool = False,
    repair_primary: bool = False,
) -> DirtyWorktreeHandoffResult:
    """Transfer dirty primary-checkout state into a clean linked task worktree."""
    if repair_primary and not drop_source:
        raise RuntimeError(
            'repair_primary requires drop_source=True so the primary checkout is clean before repair.'
        )
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    if not status.primary_is_current:
        raise RuntimeError(
            'Primary dirty-worktree handoff must run from the primary checkout root.'
        )
    scope = collect_dirty_worktree_scope(status.primary_worktree.path)
    if not scope.has_changes:
        raise RuntimeError('Primary checkout is clean; there is no dirty scope to hand off.')
    task_branch = _resolve_handoff_task_branch(status, requested=branch_name)
    bootstrap = ensure_task_worktree(
        root,
        branch_name=task_branch,
        current_root=status.primary_worktree.path,
        target_path=target_path,
        base_ref=base_ref,
        expected_primary_branch=status.expected_branch,
        repair_primary=False,
    )
    target_root = bootstrap.worktree_path.resolve()
    if _same_path(target_root, status.primary_worktree.path):
        raise RuntimeError(
            'Resolved handoff worktree path is still the primary checkout; choose a different task branch.'
        )
    target_dirty = git_is_dirty(target_root)
    if target_dirty is None:
        message = 'Unable to determine whether the handoff worktree is dirty: {0}'.format(
            target_root.as_posix()
        )
        raise RuntimeError(message)
    if target_dirty:
        message = 'Refusing to hand off into a dirty task worktree: {0}'.format(
            target_root.as_posix()
        )
        raise RuntimeError(message)
    _apply_scope_to_worktree(
        source_root=status.primary_worktree.path,
        target_root=target_root,
        scope=scope,
    )
    dropped = False
    repaired = False
    if drop_source:
        _drop_scope_from_checkout(status.primary_worktree.path, scope=scope)
        dropped = True
        if repair_primary:
            repaired_status = repair_primary_worktree_branch(
                status.primary_worktree.path,
                current_root=status.primary_worktree.path,
                expected_branch=status.expected_branch,
            )
            repaired = repaired_status.primary_matches_expected
    return DirtyWorktreeHandoffResult(
        source_status=status,
        task_branch=task_branch,
        worktree_path=target_root,
        bootstrap=bootstrap,
        scope=scope,
        dropped_from_source=dropped,
        primary_repaired=repaired,
    )


def handoff_dirty_task_worktree(
    root: Path,
    *,
    source_branch: object,
    current_root: Optional[Path] = None,
    branch_name: Optional[object] = None,
    target_path: Optional[Path] = None,
    base_ref: Optional[str] = None,
    expected_primary_branch: Optional[str] = None,
    drop_source: bool = False,
    retire_source: bool = False,
    delete: bool = False,
) -> '_DirtyTaskWorktreeHandoffResult':
    """Transfer dirty task-worktree state into a clean linked task worktree."""
    _validate_dirty_task_handoff_request(
        drop_source=drop_source,
        retire_source=retire_source,
    )
    source = _resolve_dirty_task_handoff_source(
        root,
        source_branch=source_branch,
        current_root=current_root,
        expected_primary_branch=expected_primary_branch,
    )
    target = _prepare_dirty_task_handoff_target(
        root,
        source=source,
        branch_name=branch_name,
        target_path=target_path,
        base_ref=base_ref,
    )
    _apply_scope_to_worktree(
        source_root=source.source_worktree,
        target_root=target.worktree_path,
        scope=source.scope,
    )
    dropped, retirement_result = _finalize_dirty_task_handoff(
        source=source,
        drop_source=drop_source,
        retire_source=retire_source,
        delete=delete,
    )
    return _DirtyTaskWorktreeHandoffResult(
        source_status=source.status,
        source_branch=source.source_branch,
        source_worktree_path=source.source_worktree,
        task_branch=target.task_branch,
        worktree_path=target.worktree_path,
        bootstrap=target.bootstrap,
        scope=source.scope,
        dropped_from_source=dropped,
        retirement_result=retirement_result,
    )


class _DirtyTaskWorktreeHandoffResult(NamedTuple):
    """Structured result for one dirty task-worktree handoff."""

    source_status: PrimaryWorktreeStatus
    source_branch: str
    source_worktree_path: Path
    task_branch: str
    worktree_path: Path
    bootstrap: TaskWorktreeBootstrapResult
    scope: DirtyWorktreeScope
    dropped_from_source: bool
    retirement_result: Optional[TaskWorktreeRetirementResult]


# ============================================================================
# Private Helpers
# ============================================================================


class _DirtyTaskHandoffSource(NamedTuple):
    """Resolved source context for dirty task-worktree handoff."""

    status: PrimaryWorktreeStatus
    primary_root: Path
    source_branch: str
    source_worktree: Path
    scope: DirtyWorktreeScope


class _DirtyTaskHandoffTarget(NamedTuple):
    """Prepared target context for dirty task-worktree handoff."""

    task_branch: str
    worktree_path: Path
    bootstrap: TaskWorktreeBootstrapResult


def _validate_dirty_task_handoff_request(*, drop_source: bool, retire_source: bool) -> None:
    """Validate top-level dirty task-worktree handoff flags."""
    if not retire_source or drop_source:
        return
    message = (
        'retire_source requires drop_source=True so the source task worktree is clean before '
        'retirement.'
    )
    raise RuntimeError(message)


def _resolve_dirty_task_handoff_source(
    root: Path,
    *,
    source_branch: object,
    current_root: Optional[Path],
    expected_primary_branch: Optional[str],
) -> _DirtyTaskHandoffSource:
    """Resolve and validate the source task worktree for one handoff."""
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    normalized_source_branch = normalize_task_branch_name(source_branch)
    primary_root = status.primary_worktree.path.resolve()
    source_worktree = _find_task_worktree(primary_root, branch_name=normalized_source_branch)
    if source_worktree is None:
        message = 'Task branch {0} is not checked out in an active worktree.'.format(
            normalized_source_branch
        )
        raise RuntimeError(message)
    if _same_path(status.current_root, source_worktree):
        message = (
            'Dirty task-worktree handoff for {0} must run from the primary checkout or another '
            'linked worktree.'
        ).format(normalized_source_branch)
        raise RuntimeError(message)
    scope = collect_dirty_worktree_scope(source_worktree)
    if not scope.has_changes:
        message = 'Task worktree is clean for {0}; there is no dirty scope to hand off.'.format(
            normalized_source_branch
        )
        raise RuntimeError(message)
    return _DirtyTaskHandoffSource(
        status=status,
        primary_root=primary_root,
        source_branch=normalized_source_branch,
        source_worktree=source_worktree,
        scope=scope,
    )


def _prepare_dirty_task_handoff_target(
    root: Path,
    *,
    source: _DirtyTaskHandoffSource,
    branch_name: Optional[object],
    target_path: Optional[Path],
    base_ref: Optional[str],
) -> _DirtyTaskHandoffTarget:
    """Create or reuse the clean target task worktree for one handoff."""
    task_branch = _resolve_task_worktree_handoff_branch(
        source_branch=source.source_branch,
        requested=branch_name,
    )
    bootstrap = ensure_task_worktree(
        root,
        branch_name=task_branch,
        current_root=source.status.current_root,
        target_path=target_path,
        base_ref=base_ref,
        expected_primary_branch=source.status.expected_branch,
        repair_primary=False,
    )
    target_root = bootstrap.worktree_path.resolve()
    if _same_path(target_root, source.source_worktree):
        message = (
            'Resolved handoff worktree path matches the source task worktree; choose a different '
            'task branch.'
        )
        raise RuntimeError(message)
    _require_clean_handoff_target(target_root)
    return _DirtyTaskHandoffTarget(
        task_branch=task_branch,
        worktree_path=target_root,
        bootstrap=bootstrap,
    )


def _require_clean_handoff_target(target_root: Path) -> None:
    """Ensure the handoff target worktree is clean before applying scope."""
    target_dirty = git_is_dirty(target_root)
    if target_dirty is None:
        message = 'Unable to determine whether the handoff worktree is dirty: {0}'.format(
            target_root.as_posix()
        )
        raise RuntimeError(message)
    if not target_dirty:
        return
    message = 'Refusing to hand off into a dirty task worktree: {0}'.format(target_root.as_posix())
    raise RuntimeError(message)


def _finalize_dirty_task_handoff(
    *,
    source: _DirtyTaskHandoffSource,
    drop_source: bool,
    retire_source: bool,
    delete: bool,
) -> Tuple[bool, Optional[TaskWorktreeRetirementResult]]:
    """Optionally drop and retire the source task worktree after handoff."""
    if not drop_source:
        return False, None
    if retire_source:
        _require_landed_dirty_task_handoff_source(source)
    _drop_scope_from_checkout(source.source_worktree, scope=source.scope)
    if not retire_source:
        return True, None
    retirement_result = retire_task_worktree(
        source.primary_root,
        branch_name=source.source_branch,
        current_root=source.status.current_root,
        expected_primary_branch=source.status.expected_branch,
        delete=delete,
    )
    return True, retirement_result


def _require_landed_dirty_task_handoff_source(source: _DirtyTaskHandoffSource) -> None:
    """Require the source task branch to be landed before retirement."""
    landed = _branch_is_landed_in_primary(
        source.primary_root,
        branch_name=source.source_branch,
        primary_branch=source.status.expected_branch,
    )
    if landed:
        return
    message = (
        'Source task branch {0} is not yet landed in {1}; handoff can preserve changes, but '
        'retirement requires a landed source branch.'
    ).format(
        source.source_branch,
        source.status.expected_branch,
    )
    raise RuntimeError(message)


def _resolve_handoff_task_branch(
    status: PrimaryWorktreeStatus,
    *,
    requested: Optional[object],
) -> str:
    """Return the task branch used for dirty-primary handoff."""
    token = str(requested or '').strip()
    if token:
        return normalize_task_branch_name(token)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
    current_branch = str(status.current_worktree.branch or '').strip()
    if current_branch and current_branch != status.expected_branch:
        suffix = _safe_branch_suffix(current_branch)
        return normalize_task_branch_name('primary-preserve-{0}-{1}'.format(suffix, stamp))
    return normalize_task_branch_name('primary-preserve-{0}'.format(stamp))


def _resolve_task_worktree_handoff_branch(
    *,
    source_branch: str,
    requested: Optional[object],
) -> str:
    """Return the task branch used for dirty-task handoff."""
    token = str(requested or '').strip()
    if token:
        return normalize_task_branch_name(token)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
    suffix = _handoff_branch_suffix(source_branch)
    return normalize_task_branch_name('{0}-handoff-{1}'.format(suffix, stamp))


def _handoff_branch_suffix(source_branch: str) -> str:
    """Return the stable base suffix used for auto-generated handoff branches."""
    source_suffix = str(source_branch)
    if source_suffix.startswith('task/'):
        source_suffix = source_suffix[len('task/') :]
    collapsed = _HANDOFF_SUFFIX_PATTERN.sub('', source_suffix)
    return _safe_branch_suffix(collapsed)


def _safe_branch_suffix(branch_name: str) -> str:
    """Return a branch token safe for use inside one task suffix."""
    pieces = []
    for char in str(branch_name or ''):
        if char.isalnum() or char in ('-', '_'):
            pieces.append(char.lower())
            continue
        pieces.append('-')
    token = ''.join(pieces).strip('-')
    return token or 'dirty-primary'


def _find_task_worktree(root: Path, *, branch_name: str) -> Optional[Path]:
    """Return the active worktree path for one task branch, if present."""
    for worktree in list_git_worktrees(root):
        if worktree.branch == branch_name and not worktree.is_prunable:
            return worktree.path.resolve()
    return None


def _branch_is_landed_in_primary(root: Path, *, branch_name: str, primary_branch: str) -> bool:
    """Return whether one task branch is already landed in the primary branch."""
    result = run_command(
        ['git', 'merge-base', '--is-ancestor', branch_name, primary_branch],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode == 0:
        return True
    if result.returncode != 1:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to verify merge status for {0}: {1}'.format(
            branch_name,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    return not _branch_has_unlanded_commits(
        root,
        branch_name=branch_name,
        primary_branch=primary_branch,
    )


def _branch_has_unlanded_commits(root: Path, *, branch_name: str, primary_branch: str) -> bool:
    """Return whether the branch still carries patches absent from the primary branch."""
    result = run_command(
        ['git', 'cherry', primary_branch, branch_name],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to inspect landed patch status for {0}: {1}'.format(
            branch_name,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    return any(line.strip().startswith('+ ') for line in str(result.stdout or '').splitlines())


def _apply_scope_to_worktree(
    *,
    source_root: Path,
    target_root: Path,
    scope: DirtyWorktreeScope,
) -> None:
    """Apply one captured dirty scope into the target worktree."""
    if scope.staged_patch:
        _git_apply(target_root, scope.staged_patch)
    if scope.unstaged_patch:
        _git_apply(target_root, scope.unstaged_patch)
    for rel_path in scope.untracked_paths:
        source_path = source_root / rel_path
        target_path = target_root / rel_path
        if target_path.exists():
            if (
                source_path.is_file()
                and target_path.is_file()
                and source_path.read_bytes() == target_path.read_bytes()
            ):
                continue
            message = 'Untracked handoff path already exists in target worktree: {0}'.format(
                target_path.as_posix()
            )
            raise RuntimeError(message)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, target_path)


def _drop_scope_from_checkout(root: Path, *, scope: DirtyWorktreeScope) -> None:
    """Remove one transferred dirty scope from the source checkout."""
    if scope.tracked_paths:
        _run_git(
            root,
            ['reset', '--hard', 'HEAD'],
            failure_prefix='Failed to reset tracked primary changes',
        )
    for rel_path in sorted(scope.untracked_paths, key=len, reverse=True):
        target = root / str(rel_path)
        if not target.exists():
            continue
        if target.is_dir():
            shutil.rmtree(target)
            continue
        target.unlink()


def _git_apply(root: Path, patch_text: str) -> None:
    """Apply one textual git patch payload inside the target worktree."""
    git_executable = shutil.which('git')
    if not git_executable:
        raise RuntimeError('Git executable not found on PATH.')
    result = subprocess.run(  # noqa: S603
        [git_executable, 'apply', '--3way', '--allow-empty', '--whitespace=nowarn', '-'],
        cwd=str(root),
        env=dict(os.environ),
        check=False,
        input=patch_text.encode('utf-8'),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode == 0:
        return
    detail = (result.stderr or result.stdout or b'').decode('utf-8', 'replace').strip()
    message = 'Failed to apply dirty-worktree handoff patch: {0}'.format(detail or 'unknown')
    raise RuntimeError(message)


def _git_text(root: Path, args: list) -> str:
    """Return one git text payload or raise on failure."""
    result = run_command(
        ['git', *args],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode == 0:
        return str(result.stdout or '')
    detail = str(result.stderr or result.stdout or '').strip()
    message = 'Git command failed ({0}): {1}'.format(' '.join(args), detail or 'unknown')
    raise RuntimeError(message)


def _git_lines(root: Path, args: list) -> Tuple[str, ...]:
    """Return one git line payload or raise on failure."""
    return tuple(line.strip() for line in _git_text(root, args).splitlines() if line.strip())


def _combine_paths(*groups: Tuple[str, ...]) -> Tuple[str, ...]:
    """Return stable deduplicated path tuples."""
    combined = []
    seen = set()
    for group in groups:
        for path in group:
            if path in seen:
                continue
            seen.add(path)
            combined.append(path)
    return tuple(combined)


def _run_git(root: Path, args: list, *, failure_prefix: str) -> None:
    """Run one git command or raise on failure."""
    result = run_command(
        ['git', *args],
        cwd=root,
        env=dict(os.environ),
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode == 0:
        return
    detail = str(result.stderr or result.stdout or '').strip()
    message = '{0}: {1}'.format(failure_prefix, detail or 'unknown')
    raise RuntimeError(message)


def _same_path(left: Path, right: Path) -> bool:
    """Return whether two paths resolve to the same filesystem location."""
    return os.path.normcase(str(left.resolve())) == os.path.normcase(str(right.resolve()))
