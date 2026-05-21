"""Autonomy container bootstrap command.

Responsibility: expose one public command that prepares repo-local Python paths inside Docker gate
containers before execing the requested process.
Usage: ``di-effect repo autonomy container bootstrap -- di-effect policy run``.
Boundary: environment bootstrap and process replacement only; no lifecycle orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from collections.abc import MutableMapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.process.commands.results.access import EXTERNAL_TEXT_ERRORS
from di_effect_tooling.repo.paths.packages import package_src_paths
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_HELP_TOKENS = frozenset({'-h', '--help'})
_GITDIR_PREFIX = 'gitdir:'
_HOST_WORKTREES_ROOT_ENV = 'DI_EFFECT_HOST_WORKTREES_ROOT'
_DEFAULT_HOST_WORKTREES_ROOT = Path('/host-worktrees')

# ============================================================================
# Public API
# ============================================================================


def run_bootstrap(
    argv: Sequence[str],
    *,
    env: MutableMapping[str, str] | None = None,
) -> int:
    """Prepare the container environment and exec the requested command."""
    active_env = os.environ if env is None else env
    root = repo_root()
    _prepend_repo_pythonpath(root, active_env)
    _project_linked_worktree_git_env(root, active_env)
    command = _normalize_command(argv, active_env)
    if env is not None:
        return 0
    try:
        os.execvpe(command[0], list(command), dict(active_env))  # noqa: S606
    except OSError as exc:
        emit_line(
            f'Autonomy container bootstrap failed: {exc}',
            file=sys.stderr,
            level='error',
        )
        return 127
    return 127


# ============================================================================
# Private Helpers
# ============================================================================


def _prepend_repo_pythonpath(root: Path, env: MutableMapping[str, str]) -> None:
    entries = [str(root), *(str(path) for path in package_src_paths(root))]
    current = str(env.get('PYTHONPATH', '') or '')
    if current:
        entries.append(current)
    env['PYTHONPATH'] = os.pathsep.join(collect_text_tokens(entries))


def _project_linked_worktree_git_env(root: Path, env: MutableMapping[str, str]) -> None:
    if env.get('GIT_DIR') or env.get('GIT_WORK_TREE'):
        return
    gitdir_text = _read_gitdir_pointer(root)
    if not gitdir_text:
        return
    gitdir = Path(gitdir_text)
    if not gitdir.is_absolute():
        gitdir = root.joinpath(gitdir)
    if gitdir.exists():
        return
    host_worktrees_root = Path(
        str(env.get(_HOST_WORKTREES_ROOT_ENV) or _DEFAULT_HOST_WORKTREES_ROOT)
    )
    projected_gitdir = _project_gitdir_to_host_worktrees(gitdir, host_worktrees_root)
    if projected_gitdir is None:
        return
    if _project_host_worktrees_path(gitdir, host_worktrees_root) and gitdir.exists():
        return
    env['GIT_DIR'] = projected_gitdir.as_posix()
    env['GIT_WORK_TREE'] = root.as_posix()
    common_dir = _resolve_projected_common_dir(projected_gitdir)
    if common_dir is not None:
        env['GIT_COMMON_DIR'] = common_dir.as_posix()


def _read_gitdir_pointer(root: Path) -> str:
    pointer = root / '.git'
    if not pointer.is_file():
        return ''
    try:
        lines = read_lines(pointer, errors=EXTERNAL_TEXT_ERRORS)
    except OSError:
        return ''
    for line in lines:
        normalized = line.strip()
        if normalized.startswith(_GITDIR_PREFIX):
            return normalized.removeprefix(_GITDIR_PREFIX).strip()
    return ''


def _project_gitdir_to_host_worktrees(gitdir: Path, host_worktrees_root: Path) -> Path | None:
    parts = gitdir.parts
    try:
        git_metadata_index = parts.index('.git')
    except ValueError:
        return None
    if git_metadata_index < 1:
        return None
    suffixes = (
        parts[git_metadata_index - 1 :],
        parts[git_metadata_index:],
    )
    for suffix in suffixes:
        candidate = host_worktrees_root.joinpath(*suffix)
        if candidate.exists():
            return candidate
    return None


def _project_host_worktrees_path(gitdir: Path, host_worktrees_root: Path) -> bool:
    parts = gitdir.parts
    try:
        git_metadata_index = parts.index('.git')
    except ValueError:
        return False
    if git_metadata_index < 1:
        return False
    host_parent = Path(*parts[: git_metadata_index - 1])
    if host_parent.exists():
        return gitdir.exists()
    if not host_worktrees_root.exists():
        return False
    try:
        host_parent.parent.mkdir(parents=True, exist_ok=True)
        host_parent.symlink_to(host_worktrees_root, target_is_directory=True)
    except OSError:
        return False
    return gitdir.exists()


def _resolve_projected_common_dir(projected_gitdir: Path) -> Path | None:
    commondir = projected_gitdir / 'commondir'
    if not commondir.is_file():
        return None
    try:
        common_lines = read_lines(commondir, errors=EXTERNAL_TEXT_ERRORS)
    except OSError:
        return None
    common_text = common_lines[0].strip() if common_lines else ''
    if not common_text:
        return None
    common_path = Path(common_text)
    if not common_path.is_absolute():
        common_path = projected_gitdir / common_path
    resolved_common_path = common_path.resolve(strict=False)
    if resolved_common_path.exists():
        return resolved_common_path
    return None


def _normalize_command(argv: Sequence[str], env: MutableMapping[str, str]) -> tuple[str, ...]:
    tokens = [str(token) for token in argv if str(token)]
    if tokens[:1] == ['--']:
        tokens = tokens[1:]
    if tokens:
        return tuple(tokens)
    shell = str(env.get('SHELL') or '/bin/bash')
    return (shell,)


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Sequence[str] | None = None,
    *,
    command_name: str = build_command_plane_tool_text('repo.autonomy.container.bootstrap'),
) -> int:
    """Run the container bootstrap command."""
    args = tuple(sys.argv[1:] if argv is None else argv)
    if any(arg in _HELP_TOKENS for arg in args):
        emit_line(f'Usage: {command_name} -- <command> [args...]')
        emit_line('')
        emit_line('Prepare repo-local Python import paths, then exec the requested command.')
        return 0
    return run_bootstrap(args)


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
