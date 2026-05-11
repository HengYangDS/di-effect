"""Materialize one local integration branch from a pathspec-defined slice.

Responsibility: Build one slice commit from a temporary git index so the real index stays untouched.
Usage: Import from local git scripts that need deterministic semantic-batch refs.
Boundary: Creates only local `integration/*` refs; does not publish or mutate the live worktree.
"""

# ============================================================================
# Imports
# ============================================================================

import tempfile
from pathlib import Path
from typing import Optional
from typing import Sequence

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.checked import require_command_ok
from di_effect_tooling.repo.branch_promotion.policy import normalize_branch_name
from di_effect_tooling.repo.env.files import merge_process_env

# ============================================================================
# Public API
# ============================================================================


@frozen
class SliceBranchMaterializationResult:
    """Structured result for one local slice-branch materialization cycle."""

    branch_name: str
    commit_sha: str
    tree_sha: str
    parent_ref: str
    pathspec_file: Path


def materialize_slice_branch(
    root: Path,
    *,
    branch_name: object,
    pathspec_file: object,
    message: object,
    body_lines: Sequence[object] = (),
    parent_ref: object = 'HEAD',
) -> SliceBranchMaterializationResult:
    """Materialize one local `integration/*` branch from the working tree via a temporary index."""
    root_path = Path(root).resolve()
    normalized_branch = _normalize_slice_branch_name(branch_name)
    resolved_pathspec = _resolve_pathspec_file(pathspec_file, root=root_path)
    normalized_parent = _normalize_parent_ref(parent_ref)
    commit_message = _compose_commit_message(message, body_lines=body_lines)
    temp_index_path = _create_temp_index_path()
    git_env = _build_git_env(temp_index_path)
    try:
        _run_git_checked(
            root_path,
            ['read-tree', normalized_parent],
            env=git_env,
            label='initialize temporary slice index',
        )
        _run_git_checked(
            root_path,
            [
                'add',
                '-f',
                '--pathspec-from-file',
                _pathspec_argument(root_path, resolved_pathspec),
            ],
            env=git_env,
            label='populate temporary slice index',
        )
        _assert_slice_has_changes(root_path, env=git_env)
        tree_sha = _run_git_checked(
            root_path,
            ['write-tree'],
            env=git_env,
            label='write temporary slice tree',
        )
        commit_sha = _run_git_checked(
            root_path,
            ['commit-tree', tree_sha, '-p', normalized_parent],
            env=git_env,
            label='create temporary slice commit',
            input_text=commit_message,
        )
    finally:
        _unlink_if_exists(temp_index_path)
    _run_git_checked(
        root_path,
        ['branch', '-f', normalized_branch, commit_sha],
        label='materialize local slice branch',
    )
    return SliceBranchMaterializationResult(
        branch_name=normalized_branch,
        commit_sha=commit_sha,
        tree_sha=tree_sha,
        parent_ref=normalized_parent,
        pathspec_file=resolved_pathspec,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_slice_branch_name(value: object) -> str:
    branch_text = normalize_branch_name(value).strip().strip('/')
    if not branch_text:
        raise ValueError('Slice branch name must be non-empty.')
    if '/' not in branch_text:
        branch_text = f'integration/{branch_text}'
    if not branch_text.startswith('integration/'):
        raise ValueError('Slice branch must use integration/* naming.')
    if branch_text == 'integration':
        raise ValueError('Slice branch must include a suffix after integration/.')
    return branch_text


def _unlink_if_exists(path: Path) -> None:
    """Remove one path when present."""
    try:
        path.unlink()
    except FileNotFoundError:
        return


def _resolve_pathspec_file(value: object, *, root: Path) -> Path:
    token = str(value or '').strip()
    if not token:
        raise ValueError('Pathspec file must be non-empty.')
    candidate = Path(token)
    resolved = candidate if candidate.is_absolute() else (root / candidate)
    resolved = resolved.resolve()
    if not resolved.is_file():
        message = f'Pathspec file does not exist: {resolved.as_posix()}'
        raise ValueError(message)
    return resolved


def _normalize_parent_ref(value: object) -> str:
    token = str(value or '').strip()
    if not token:
        raise ValueError('Parent ref must be non-empty.')
    return token


def _compose_commit_message(message: object, *, body_lines: Sequence[object]) -> str:
    subject = str(message or '').strip()
    if not subject:
        raise ValueError('Commit message must be non-empty.')
    lines = [subject]
    body = [str(item or '').rstrip() for item in body_lines if str(item or '').strip()]
    if body:
        lines.extend(['', *body])
    return '\n'.join(lines) + '\n'


def _create_temp_index_path() -> Path:
    with tempfile.NamedTemporaryFile(prefix='di-slice-index-', delete=False) as handle:
        return Path(handle.name)


def _build_git_env(index_path: Path) -> dict:
    return merge_process_env({'GIT_INDEX_FILE': index_path.as_posix()})


def _pathspec_argument(root: Path, pathspec_file: Path) -> str:
    try:
        return pathspec_file.relative_to(root).as_posix()
    except ValueError:
        return pathspec_file.as_posix()


def _assert_slice_has_changes(root: Path, *, env: dict) -> None:
    result = run_command(
        ['git', 'diff', '--cached', '--quiet'],
        cwd=root,
        env=env,
        stdout=None,
        stderr=None,
        check=False,
        text=True,
        encoding='utf-8',
    )
    if command_exit_code(result) == 1:
        return
    if command_ok(result):
        raise RuntimeError('Slice pathspec produced no changes against the parent ref.')
    raise RuntimeError('Failed to inspect temporary slice diff state.')


def _run_git_checked(
    root: Path,
    args: Sequence[str],
    *,
    env: Optional[dict] = None,
    label: str,
    input_text: Optional[str] = None,
) -> str:
    result = run_command(
        ['git', *list(args)],
        cwd=root,
        env=env,
        capture_output=True,
        check=False,
        text=True,
        encoding='utf-8',
        input=input_text,
    )
    require_command_ok(result, label, default_detail='unknown git error')
    return command_stdout(result).strip()
