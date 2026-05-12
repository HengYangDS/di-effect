"""Dirty-worktree handoff transfer helpers.

Responsibility: manage clean-target validation, scope apply, and source cleanup for handoff.
Usage: import from primary/task handoff orchestrators and focused handoff tests.
Boundary: transfer and cleanup only; branch resolution and orchestration stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from typing import List

from di_effect_tooling.git.commands.refs import git_is_dirty
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.checked import command_failure_message
from di_effect_tooling.process.commands.results.checked import require_command_ok
from di_effect_tooling.repo.task_worktree.handoff.scope import DirtyWorktreeScope

# ============================================================================
# Public API
# ============================================================================


def require_clean_handoff_target(target_root: Path) -> None:
    """Ensure the handoff target worktree is clean before applying scope."""
    target_dirty = git_is_dirty(target_root)
    if target_dirty is None:
        message = (
            f'Unable to determine whether the handoff worktree is dirty: {target_root.as_posix()}'
        )
        raise RuntimeError(message)
    if not target_dirty:
        return
    message = f'Refusing to hand off into a dirty task worktree: {target_root.as_posix()}'
    raise RuntimeError(message)


def apply_scope_to_worktree(
    *,
    source_root: Path,
    target_root: Path,
    scope: DirtyWorktreeScope,
) -> None:
    """Apply one captured dirty scope into the target worktree."""
    if scope.staged_patch:
        git_apply(target_root, scope.staged_patch)
    if scope.unstaged_patch:
        git_apply(target_root, scope.unstaged_patch)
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
            message = f'Untracked handoff path already exists in target worktree: {target_path.as_posix()}'
            raise RuntimeError(message)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, target_path)


def drop_scope_from_checkout(root: Path, *, scope: DirtyWorktreeScope) -> None:
    """Remove one transferred dirty scope from the source checkout."""
    if scope.tracked_paths:
        _run_git(
            root,
            ['reset', '--hard', 'HEAD'],
            label='reset tracked primary changes',
        )
    for rel_path in sorted(scope.untracked_paths, key=lambda path: len(str(path)), reverse=True):
        target = root / str(rel_path)
        if not target.exists():
            continue
        if target.is_dir():
            shutil.rmtree(target)
            continue
        target.unlink()


def git_apply(root: Path, patch_text: str) -> None:
    """Apply one textual git patch payload inside the target worktree."""
    git_executable = shutil.which('git')
    if not git_executable:
        raise RuntimeError('Git executable not found on PATH.')
    patch_bytes = patch_text.encode('utf-8')
    result = _run_git_apply(root, git_executable, patch_bytes, allow_empty=True)
    if command_ok(result):
        return
    if _git_apply_allow_empty_unsupported(result):
        result = _run_git_apply(root, git_executable, patch_bytes, allow_empty=False)
        if command_ok(result):
            return
    raise RuntimeError(
        command_failure_message(
            'apply dirty-worktree handoff patch',
            result,
            default_detail='unknown',
        )
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_git_apply(
    root: Path, git_executable: str, patch_bytes: bytes, *, allow_empty: bool
) -> object:
    args = [git_executable, 'apply', '--3way']
    if allow_empty:
        args.append('--allow-empty')
    args.extend(('--whitespace=nowarn', '-'))
    return run_command(
        args,
        cwd=root,
        check=False,
        input=patch_bytes,
        capture_output=True,
        text=False,
    )


def _git_apply_allow_empty_unsupported(result: object) -> bool:
    stderr = command_stderr(result).lower()
    return 'unknown option' in stderr and 'allow-empty' in stderr


def _run_git(root: Path, args: List[str], *, label: str) -> None:
    result = run_command(
        ['git', *args],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(result, label, default_detail='unknown')
