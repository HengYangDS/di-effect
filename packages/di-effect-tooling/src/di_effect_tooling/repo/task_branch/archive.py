"""Task-branch archive helpers.

Responsibility: Preserve local task refs into off-repo bundles and optionally delete them.
Usage: Import from repo-local task-branch cleanup command surfaces.
Boundary: Write archive payloads outside the repo and delete refs only after verification.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import evolve
from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.runtime.time import utc_now_token
from di_effect_tooling.git.commands.refs import git_ref_exists
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.checked import require_command_ok
from di_effect_tooling.repo.branch_naming import branch_name_slug
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name
from di_effect_tooling.repo.task_worktree.primary.repair import prune_git_worktrees
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus
from di_effect_tooling.repo.task_worktree.primary.status import WorktreeInfo
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch
from di_effect_tooling.repo.task_worktree.primary.status import list_git_worktrees

# ============================================================================
# Types and Constants
# ============================================================================

_ARCHIVE_SUFFIX_FORMAT = '{0:02d}'
_WINDOWS_LONG_PATH_THRESHOLD = 248

# ============================================================================
# Public API
# ============================================================================


@frozen
class ArchivedTaskBranchRef:
    """Structured archive payload for one local task-branch ref."""

    branch_name: str
    branch_head: str
    archive_dir: Path
    bundle_path: Path
    remote_refs_at_head: Tuple[str, ...]
    branch_to_primary_unique_count: int
    primary_to_branch_unique_count: int
    deleted: bool


@frozen
class TaskBranchRefArchiveBatchResult:
    """Structured result for one batch task-branch archive run."""

    primary_status: PrimaryWorktreeStatus
    archive_root: Path
    archived_refs: Tuple[ArchivedTaskBranchRef, ...]


def archive_task_branch_refs(
    root: Path,
    *,
    branch_names: Sequence[object],
    current_root: Optional[Path] = None,
    archive_root: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
    delete: bool = False,
) -> TaskBranchRefArchiveBatchResult:
    """Archive one or more local task-branch refs into preservation bundles."""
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
            message = f'Task branch {branch_name} is checked out in an active worktree: {binding_path.as_posix()}'
            raise RuntimeError(message)
        if not git_ref_exists(root, f'refs/heads/{branch_name}'):
            message = f'Local task branch ref does not exist: {branch_name}'
            raise RuntimeError(message)


def _resolve_archive_root(primary_root: Path, *, archive_root: Optional[Path]) -> Path:
    if archive_root is not None:
        return Path(archive_root).resolve()
    preservation_root = primary_root.parent / f'preservation-{primary_root.name}'
    stamp = utc_now_token(separator='_', suffix='')
    return _next_available_archive_root(preservation_root, stamp=stamp)


def _next_available_archive_root(preservation_root: Path, *, stamp: str) -> Path:
    base_name = f'branch-cleanup-{stamp}'
    base_root = preservation_root / base_name
    if not _path_exists(base_root):
        return base_root.resolve()
    for index in range(1, 100):
        candidate = preservation_root / f'{base_name}-{_ARCHIVE_SUFFIX_FORMAT.format(index)}'
        if not _path_exists(candidate):
            return candidate.resolve()
    message = f'Unable to resolve unique archive root under {preservation_root.as_posix()} for stamp {stamp}'
    raise RuntimeError(message)


def _prepare_archive_root(archive_root: Path) -> None:
    if _path_exists(archive_root):
        if not _path_is_dir(archive_root):
            message = f'Archive root is not a directory: {archive_root}'
            raise RuntimeError(message)
        existing = next(_normalize_long_path(archive_root).iterdir(), None)
        if existing is not None:
            message = f'Archive root must be empty before use: {archive_root.as_posix()}'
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
        label=f'resolve branch HEAD for {branch_name}',
    )
    branch_dir = archive_root / branch_name_slug(branch_name)
    _mkdir_long_path(branch_dir, parents=True, exist_ok=False)
    branch_to_primary_unique_count = _git_int_required(
        root,
        ['rev-list', '--count', f'{primary_branch}..{branch_name}'],
        label=f'count commits unique to {branch_name}',
    )
    primary_to_branch_unique_count = _git_int_required(
        root,
        ['rev-list', '--count', f'{branch_name}..{primary_branch}'],
        label=f'count commits unique to {primary_branch}',
    )
    remote_refs_at_head = _git_lines(
        root,
        [
            'for-each-ref',
            '--format=%(refname:short) %(objectname)',
            f'--points-at={branch_head}',
            'refs/remotes',
        ],
        label=f'list remote refs that point at {branch_name}',
    )
    bundle_path = branch_dir / f'{branch_name_slug(branch_name)}.bundle'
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
            label=f'render unique commit log for {branch_name}',
            allow_empty=True,
        ),
    )
    _write_text(
        branch_dir / 'cherry.txt',
        _git_output_required(
            root,
            ['cherry', primary_branch, branch_name],
            label=f'compare patch equivalence for {branch_name}',
            allow_empty=True,
        ),
    )
    _write_text(
        branch_dir / 'branch_to_primary_unique_count.txt',
        f'{branch_to_primary_unique_count}\n',
    )
    _write_text(
        branch_dir / 'primary_to_branch_unique_count.txt',
        f'{primary_to_branch_unique_count}\n',
    )
    _write_text(
        branch_dir / 'remote-refs-points-at-head.txt',
        '\n'.join(remote_refs_at_head).strip() + ('\n' if remote_refs_at_head else ''),
    )
    _run_git_checked(
        root,
        ['bundle', 'create', str(bundle_path), branch_name],
        label=f'create bundle for {branch_name}',
    )
    _write_text(
        branch_dir / 'bundle-verify.txt',
        _git_output_required(
            root,
            ['bundle', 'verify', str(bundle_path)],
            label=f'verify bundle for {branch_name}',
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
            label=f'delete local ref {item.branch_name}',
        )
        deleted_refs.append(cast(ArchivedTaskBranchRef, evolve(item, deleted=True)))
    return deleted_refs


def _write_archive_readme(
    archive_root: Path,
    *,
    primary_branch: str,
    archived_refs: Sequence[ArchivedTaskBranchRef],
) -> None:
    archived_names = [f'- {item.branch_name}' for item in archived_refs]
    deleted_names = [f'- {item.branch_name}' for item in archived_refs if item.deleted]
    readme_lines = [
        'Local task-branch cleanup archive',
        '',
        'These bundles preserve local task-branch refs before optional local ref deletion.',
        '',
        'Recovery:',
        '  git clone <repo> restore-repo',
        '  git -C restore-repo fetch <bundle-file> <branch-name>:<branch-name>',
        '',
        f'Primary integration branch: {primary_branch}',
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


def _git_int_required(root: Path, args: Sequence[str], *, label: str) -> int:
    raw_value = _git_output_required(root, list(args), label=label)
    try:
        return int(raw_value.strip() or '0')
    except ValueError as exc:
        message = f'{label} returned a non-integer value: {raw_value}'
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
    require_command_ok(completed, label)
    output = command_stdout(completed)
    if not output.strip():
        output = command_stderr(completed)
    if allow_empty:
        return output
    if output.strip():
        return output.strip()
    message = f'{label} returned empty output'
    raise RuntimeError(message)


def _run_git_checked(root: Path, args: Sequence[str], *, label: str) -> None:
    completed = _run_git(root, list(args))
    require_command_ok(completed, label)


def _run_git(root: Path, args: Sequence[str]) -> object:
    return run_command(
        ['git', *list(args)],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )


def _write_text(path: Path, content: str) -> None:
    write_text_path(_normalize_long_path(path), content, encoding='utf-8')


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
