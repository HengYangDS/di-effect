"""Task-branch archive helpers.

Responsibility: Preserve local task refs into off-repo bundles and optionally delete them.
Usage: Import from repo-local git cleanup scripts.
Boundary: Write archive payloads outside the repo and delete refs only after verification.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import write_text
from di_effect_tooling.git.commands import git_ref_exists
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo._branch_naming_common import branch_name_slug
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch
from di_effect_tooling.repo.worktree_runtime import list_git_worktrees
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name
from di_effect_tooling.repo.worktree_runtime import prune_git_worktrees

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ArchivedTaskBranchRef',
    'TaskBranchRefArchiveBatchResult',
    'archive_task_branch_refs',
]

# ============================================================================
# Types and Constants
# ============================================================================

_ARCHIVE_STAMP_FORMAT = '%Y%m%d_%H%M%S'
_ARCHIVE_SUFFIX_FORMAT = '{0:02d}'
_WINDOWS_LONG_PATH_THRESHOLD = 248


class ArchivedTaskBranchRef(NamedTuple):
    """Structured archive payload for one local task-branch ref.

    Attributes:
        branch_name (str): Archived local task branch name.
        branch_head (str): Commit hash at the branch head when archived.
        archive_dir (Path): Directory that stores the archived branch payload.
        bundle_path (Path): Git bundle written for the archived branch.
        remote_refs_at_head (Tuple[str, ...]): Remote refs that already point at the branch head.
        branch_to_primary_unique_count (int): Commits unique to the branch versus the primary
            branch.
        primary_to_branch_unique_count (int): Commits unique to the primary branch versus the task
            branch.
        deleted (bool): Whether the local branch ref was deleted after archiving.
    """

    branch_name: str
    branch_head: str
    archive_dir: Path
    bundle_path: Path
    remote_refs_at_head: Tuple[str, ...]
    branch_to_primary_unique_count: int
    primary_to_branch_unique_count: int
    deleted: bool


class TaskBranchRefArchiveBatchResult(NamedTuple):
    """Structured result for one batch task-branch archive run.

    Attributes:
        primary_status (PrimaryWorktreeStatus): Primary-worktree status used for the archive run.
        archive_root (Path): Archive batch root that stores the generated payload.
        archived_refs (Tuple[ArchivedTaskBranchRef, ...]): Archived branch results for the batch.
    """

    primary_status: PrimaryWorktreeStatus
    archive_root: Path
    archived_refs: Tuple[ArchivedTaskBranchRef, ...]


# ============================================================================
# Public API
# ============================================================================


def archive_task_branch_refs(
    root: Path,
    *,
    branch_names: Sequence[object],
    current_root: Optional[Path] = None,
    archive_root: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
    delete: bool = False,
) -> TaskBranchRefArchiveBatchResult:
    """Archive one or more local task-branch refs into preservation bundles.

    Args:
        root (Path): Repository root for the current checkout context.
        branch_names (Sequence[object]): Task-branch suffixes or full ``task/*`` branch names.
        current_root (Optional[Path]): Current checkout root when running from a linked worktree.
        archive_root (Optional[Path]): Explicit archive batch root override.
        expected_primary_branch (Optional[str]): Explicit primary integration branch override.
        delete (bool): Delete local refs after archive and bundle verification succeed.

    Returns:
        TaskBranchRefArchiveBatchResult: Structured archive result for the batch.

    """
    normalized_branches = _normalize_requested_branch_names(branch_names)
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    primary_root = status.primary_worktree.path.resolve()
    prune_git_worktrees(primary_root)
    worktrees = list_git_worktrees(primary_root)
    _assert_branches_archivable(primary_root, worktrees=worktrees, branch_names=normalized_branches)

    resolved_archive_root = _resolve_archive_root(
        primary_root,
        archive_root=archive_root,
    )
    _prepare_archive_root(resolved_archive_root)

    primary_head = _git_output_required(
        primary_root,
        ['rev-parse', status.expected_branch],
        label='resolve primary branch HEAD',
    )
    archived_refs = [
        _archive_one_branch(
            primary_root,
            archive_root=resolved_archive_root,
            branch_name=branch_name,
            primary_branch=status.expected_branch,
            primary_head=primary_head,
        )
        for branch_name in normalized_branches
    ]
    if delete:
        archived_refs = _delete_archived_branch_refs(primary_root, archived_refs)
    _write_archive_readme(
        resolved_archive_root,
        primary_branch=status.expected_branch,
        archived_refs=archived_refs,
    )
    return TaskBranchRefArchiveBatchResult(
        primary_status=status,
        archive_root=resolved_archive_root,
        archived_refs=tuple(archived_refs),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_requested_branch_names(branch_names: Sequence[object]) -> Tuple[str, ...]:
    normalized: List[str] = []
    seen = set()
    for raw_name in branch_names:
        branch_name = normalize_task_branch_name(raw_name)
        if branch_name in seen:
            continue
        seen.add(branch_name)
        normalized.append(branch_name)
    if not normalized:
        raise ValueError('At least one task branch is required.')
    return tuple(normalized)


def _assert_branches_archivable(
    root: Path,
    *,
    worktrees: Tuple[WorktreeInfo, ...],
    branch_names: Sequence[str],
) -> None:
    active_bindings = {
        str(worktree.branch or '').strip(): worktree.path.resolve()
        for worktree in worktrees
        if str(worktree.branch or '').strip() and not worktree.is_prunable
    }
    for branch_name in branch_names:
        binding_path = active_bindings.get(branch_name)
        if binding_path is not None:
            message = 'Task branch {0} is checked out in an active worktree: {1}'.format(
                branch_name,
                binding_path.as_posix(),
            )
            raise RuntimeError(message)
        if not git_ref_exists(root, 'refs/heads/{0}'.format(branch_name)):
            message = 'Local task branch ref does not exist: {0}'.format(branch_name)
            raise RuntimeError(message)


def _resolve_archive_root(primary_root: Path, *, archive_root: Optional[Path]) -> Path:
    if archive_root is not None:
        return Path(archive_root).resolve()
    preservation_root = primary_root.parent / 'preservation-{0}'.format(primary_root.name)
    stamp = datetime.now(timezone.utc).strftime(_ARCHIVE_STAMP_FORMAT)
    return _next_available_archive_root(preservation_root, stamp=stamp)


def _next_available_archive_root(preservation_root: Path, *, stamp: str) -> Path:
    base_name = 'branch-cleanup-{0}'.format(stamp)
    base_root = preservation_root / base_name
    if not _path_exists(base_root):
        return base_root.resolve()
    for index in range(1, 100):
        candidate = preservation_root / '{0}-{1}'.format(
            base_name,
            _ARCHIVE_SUFFIX_FORMAT.format(index),
        )
        if not _path_exists(candidate):
            return candidate.resolve()
    message = 'Unable to resolve unique archive root under {0} for stamp {1}'.format(
        preservation_root.as_posix(),
        stamp,
    )
    raise RuntimeError(message)


def _prepare_archive_root(archive_root: Path) -> None:
    if _path_exists(archive_root):
        if not _path_is_dir(archive_root):
            message = 'Archive root is not a directory: {0}'.format(archive_root)
            raise RuntimeError(message)
        existing = next(_normalize_long_path(archive_root).iterdir(), None)
        if existing is not None:
            message = 'Archive root must be empty before use: {0}'.format(archive_root.as_posix())
            raise RuntimeError(message)
        return
    _mkdir_long_path(archive_root, parents=True, exist_ok=False)


def _archive_one_branch(
    root: Path,
    *,
    archive_root: Path,
    branch_name: str,
    primary_branch: str,
    primary_head: str,
) -> ArchivedTaskBranchRef:
    branch_head = _git_output_required(
        root,
        ['rev-parse', branch_name],
        label='resolve branch HEAD for {0}'.format(branch_name),
    )
    branch_dir = archive_root / _branch_archive_dirname(branch_name)
    _mkdir_long_path(branch_dir, parents=True, exist_ok=False)
    branch_to_primary_unique_count = _git_int_required(
        root,
        ['rev-list', '--count', '{0}..{1}'.format(primary_branch, branch_name)],
        label='count commits unique to {0}'.format(branch_name),
    )
    primary_to_branch_unique_count = _git_int_required(
        root,
        ['rev-list', '--count', '{0}..{1}'.format(branch_name, primary_branch)],
        label='count commits unique to {0}'.format(primary_branch),
    )
    remote_refs_at_head = _git_lines(
        root,
        [
            'for-each-ref',
            '--format=%(refname:short) %(objectname)',
            '--points-at={0}'.format(branch_head),
            'refs/remotes',
        ],
        label='list remote refs that point at {0}'.format(branch_name),
    )
    bundle_path = branch_dir / '{0}.bundle'.format(_branch_archive_dirname(branch_name))
    _write_text(branch_dir / 'branch-head.txt', branch_head + '\n')
    _write_text(branch_dir / 'primary-branch.txt', primary_branch + '\n')
    _write_text(branch_dir / 'primary-head.txt', primary_head + '\n')
    _write_text(
        branch_dir / 'log.txt',
        _git_output_required(
            root,
            [
                'log',
                '--oneline',
                '--decorate',
                '--no-abbrev-commit',
                branch_name,
                '--not',
                primary_branch,
            ],
            label='render unique commit log for {0}'.format(branch_name),
            allow_empty=True,
        ),
    )
    _write_text(
        branch_dir / 'cherry.txt',
        _git_output_required(
            root,
            ['cherry', primary_branch, branch_name],
            label='compare patch equivalence for {0}'.format(branch_name),
            allow_empty=True,
        ),
    )
    _write_text(
        branch_dir / 'branch_to_primary_unique_count.txt',
        '{0}\n'.format(branch_to_primary_unique_count),
    )
    _write_text(
        branch_dir / 'primary_to_branch_unique_count.txt',
        '{0}\n'.format(primary_to_branch_unique_count),
    )
    _write_text(
        branch_dir / 'remote-refs-points-at-head.txt',
        '\n'.join(remote_refs_at_head).strip() + ('\n' if remote_refs_at_head else ''),
    )
    _run_git_checked(
        root,
        ['bundle', 'create', str(bundle_path), branch_name],
        label='create bundle for {0}'.format(branch_name),
    )
    _write_text(
        branch_dir / 'bundle-verify.txt',
        _git_output_required(
            root,
            ['bundle', 'verify', str(bundle_path)],
            label='verify bundle for {0}'.format(branch_name),
        ),
    )
    return ArchivedTaskBranchRef(
        branch_name=branch_name,
        branch_head=branch_head,
        archive_dir=branch_dir.resolve(),
        bundle_path=bundle_path.resolve(),
        remote_refs_at_head=tuple(remote_refs_at_head),
        branch_to_primary_unique_count=branch_to_primary_unique_count,
        primary_to_branch_unique_count=primary_to_branch_unique_count,
        deleted=False,
    )


def _delete_archived_branch_refs(
    root: Path,
    archived_refs: Sequence[ArchivedTaskBranchRef],
) -> List[ArchivedTaskBranchRef]:
    deleted_refs: List[ArchivedTaskBranchRef] = []
    for item in archived_refs:
        _run_git_checked(
            root,
            ['branch', '-D', item.branch_name],
            label='delete local ref {0}'.format(item.branch_name),
        )
        deleted_refs.append(
            ArchivedTaskBranchRef(
                branch_name=item.branch_name,
                branch_head=item.branch_head,
                archive_dir=item.archive_dir,
                bundle_path=item.bundle_path,
                remote_refs_at_head=item.remote_refs_at_head,
                branch_to_primary_unique_count=item.branch_to_primary_unique_count,
                primary_to_branch_unique_count=item.primary_to_branch_unique_count,
                deleted=True,
            )
        )
    return deleted_refs


def _write_archive_readme(
    archive_root: Path,
    *,
    primary_branch: str,
    archived_refs: Sequence[ArchivedTaskBranchRef],
) -> None:
    archived_names = ['- {0}'.format(item.branch_name) for item in archived_refs]
    deleted_names = ['- {0}'.format(item.branch_name) for item in archived_refs if item.deleted]
    readme_lines = [
        'Local task-branch cleanup archive',
        '',
        'These bundles preserve local task-branch refs before optional local ref deletion.',
        '',
        'Recovery:',
        '  git clone <repo> restore-repo',
        '  git -C restore-repo fetch <bundle-file> <branch-name>:<branch-name>',
        '',
        'Primary integration branch: {0}'.format(primary_branch),
        '',
        'Archived refs:',
        *archived_names,
    ]
    if deleted_names:
        readme_lines.extend(
            [
                '',
                'Deleted local refs after bundle verification:',
                *deleted_names,
            ]
        )
    else:
        readme_lines.extend(
            [
                '',
                'Local refs preserved in the working repository.',
            ]
        )
    _write_text(archive_root / 'README.txt', '\n'.join(readme_lines).rstrip() + '\n')


def _branch_archive_dirname(branch_name: str) -> str:
    return branch_name_slug(branch_name)


def _git_int_required(root: Path, args: Sequence[str], *, label: str) -> int:
    raw_value = _git_output_required(root, list(args), label=label)
    try:
        return int(raw_value.strip() or '0')
    except ValueError as exc:
        message = '{0} returned a non-integer value: {1}'.format(label, raw_value)
        raise RuntimeError(message) from exc


def _git_lines(root: Path, args: Sequence[str], *, label: str) -> List[str]:
    output = _git_output_required(root, list(args), label=label, allow_empty=True)
    return [line.strip() for line in output.splitlines() if line.strip()]


def _git_output_required(
    root: Path,
    args: Sequence[str],
    *,
    label: str,
    allow_empty: bool = False,
) -> str:
    completed = _run_git(root, list(args))
    if completed.returncode != 0:
        detail = str(completed.stderr or completed.stdout or '').strip()
        message = 'Failed to {0}: {1}'.format(label, detail or 'unknown error')
        raise RuntimeError(message)
    output = str(completed.stdout or '')
    if not output.strip():
        output = str(completed.stderr or '')
    if allow_empty:
        return output
    if output.strip():
        return output.strip()
    message = '{0} returned empty output'.format(label)
    raise RuntimeError(message)


def _run_git_checked(root: Path, args: Sequence[str], *, label: str) -> None:
    completed = _run_git(root, list(args))
    if completed.returncode == 0:
        return
    detail = str(completed.stderr or completed.stdout or '').strip()
    message = 'Failed to {0}: {1}'.format(label, detail or 'unknown error')
    raise RuntimeError(message)


def _run_git(root: Path, args: Sequence[str]):
    return run_command(
        ['git', *list(args)],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )


def _write_text(path: Path, content: str) -> None:
    _mkdir_long_path(path.parent, parents=True, exist_ok=True)
    write_text(_normalize_long_path(path), content, encoding='utf-8')


def _path_exists(path: Path) -> bool:
    return _normalize_long_path(path).exists()


def _path_is_dir(path: Path) -> bool:
    return _normalize_long_path(path).is_dir()


def _mkdir_long_path(path: Path, *, parents: bool, exist_ok: bool) -> None:
    _normalize_long_path(path).mkdir(parents=parents, exist_ok=exist_ok)


def _normalize_long_path(path: Path) -> Path:
    if os.name != 'nt':
        return path
    path_str = str(path)
    if path_str.startswith('\\\\?\\'):
        return path
    if path.is_absolute() and len(path_str) < _WINDOWS_LONG_PATH_THRESHOLD:
        return path
    try:
        resolved = path.resolve()
    except OSError:
        resolved = path
    resolved_str = str(resolved)
    if resolved_str.startswith('\\\\?\\'):
        return resolved
    if len(resolved_str) < _WINDOWS_LONG_PATH_THRESHOLD:
        return resolved
    if resolved_str.startswith('\\\\'):
        return Path('\\\\?\\UNC\\' + resolved_str.lstrip('\\'))
    return Path('\\\\?\\' + resolved_str)
