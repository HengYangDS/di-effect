#!/usr/bin/env python
"""Create one task worktree while preserving the primary checkout invariant.

Responsibility: Create ``task/*`` worktrees from the canonical integration branch and optionally
bootstrap them for local PyCharm use.
Usage: Run via ``python -m scripts.git.create_task_worktree <task-branch>``.
Boundary: May mutate git state only by adding one linked worktree, repairing the primary checkout,
and running explicit local IDE post-actions against the created worktree.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_ref_exists
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from di_effect_tooling.repo.worktree_runtime import build_default_task_worktree_path
from di_effect_tooling.repo.worktree_runtime import list_git_worktrees
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name
from di_effect_tooling.repo.worktree_runtime import repair_primary_worktree_branch

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PYCHARM_LAUNCHER_ENV_NAMES = (
    'DI_EFFECT_PYCHARM_LAUNCHER',
    'PYCHARM_LAUNCHER',
)
_PYCHARM_LAUNCHER_CANDIDATES = (
    'pycharm64.exe',
    'pycharm.exe',
    'charm.exe',
    'idea64.exe',
    'idea.exe',
    'pycharm',
    'charm',
    'idea',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Create a task/* worktree while keeping the primary checkout pinned to dev.',
    add_completion=False,
)

_BRANCH_ARGUMENT = typer.Argument(
    ...,
    metavar='TASK_BRANCH',
    help='Task branch suffix or full task/* branch name.',
)
_PATH_OPTION = typer.Option(
    None,
    '--path',
    help='Target worktree path (default: sibling path derived from the primary checkout).',
)
_BASE_REF_OPTION = typer.Option(
    None,
    '--base-ref',
    help='Start ref for new task branches (default: dev or origin/dev).',
)
_IDE_APPLY_OPTION = typer.Option(
    False,
    '--ide-apply',
    help='Apply the tracked PyCharm .idea template inside the created worktree.',
)
_OPEN_PYCHARM_OPTION = typer.Option(
    False,
    '--open-pycharm',
    help='Open the created worktree in PyCharm after creation succeeds.',
)
_PYCHARM_LAUNCHER_OPTION = typer.Option(
    None,
    '--pycharm-launcher',
    help='Explicit PyCharm launcher path or command name.',
)


@app.command()
def run(
    ctx: typer.Context,
    branch: str = _BRANCH_ARGUMENT,
    path: Optional[str] = _PATH_OPTION,
    base_ref: Optional[str] = _BASE_REF_OPTION,
    ide_apply: bool = _IDE_APPLY_OPTION,
    open_pycharm: bool = _OPEN_PYCHARM_OPTION,
    pycharm_launcher: Optional[str] = _PYCHARM_LAUNCHER_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Create one task worktree."""
    args = SimpleNamespace(
        branch=branch,
        path=path,
        base_ref=base_ref,
        ide_apply=ide_apply,
        open_pycharm=open_pycharm,
        pycharm_launcher=pycharm_launcher,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args, current_root=repo_root())


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace, *, current_root: Path) -> int:
    """Run one task-worktree creation cycle."""
    try:
        normalized_branch = normalize_task_branch_name(getattr(args, 'branch', ''))
        status = repair_primary_worktree_branch(current_root, current_root=current_root)
        primary_root = status.primary_worktree.path
        target_path = _resolve_target_path(
            primary_root=primary_root,
            branch_name=normalized_branch,
            raw_path=getattr(args, 'path', None),
        )
        command = _build_worktree_add_command(
            primary_root,
            worktrees=list_git_worktrees(primary_root),
            branch_name=normalized_branch,
            target_path=target_path,
            base_ref=str(getattr(args, 'base_ref', '') or '').strip() or None,
            expected_branch=status.expected_branch,
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2

    emit_line(
        'Creating {0} at {1} from primary checkout {2}.'.format(
            normalized_branch,
            target_path.as_posix(),
            primary_root.as_posix(),
        )
    )
    result = run_command(
        command,
        cwd=primary_root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        emit_line(
            'git worktree add failed: {0}'.format(detail or 'unknown error'),
            file=sys.stderr,
        )
        return 1

    try:
        final_status = repair_primary_worktree_branch(
            primary_root,
            current_root=current_root,
            expected_branch=status.expected_branch,
        )
    except RuntimeError as exc:
        emit_line(str(exc), file=sys.stderr)
        return 1

    emit_line('Created worktree: {0}'.format(target_path.as_posix()))
    emit_line(
        'Primary checkout remains on {0}: {1}'.format(
            final_status.expected_branch,
            final_status.primary_worktree.path.as_posix(),
        )
    )
    try:
        _run_post_create_actions(args, worktree_root=target_path)
    except RuntimeError as exc:
        emit_line(str(exc), file=sys.stderr)
        return 1
    return 0


def _build_worktree_add_command(
    root: Path,
    *,
    worktrees: Iterable[WorktreeInfo],
    branch_name: str,
    target_path: Path,
    base_ref: Optional[str],
    expected_branch: str,
) -> List[str]:
    """Build one ``git worktree add`` command."""
    normalized_branch = normalize_task_branch_name(branch_name)
    resolved_target = target_path.resolve()
    worktree_rows = tuple(worktrees)
    _assert_target_path_available(worktree_rows, resolved_target)
    _assert_branch_not_active(worktree_rows, normalized_branch)
    local_branch_ref = 'refs/heads/{0}'.format(normalized_branch)
    if git_ref_exists(root, local_branch_ref):
        return ['git', 'worktree', 'add', str(resolved_target), normalized_branch]
    start_ref = _resolve_start_ref(root, expected_branch=expected_branch, requested=base_ref)
    return ['git', 'worktree', 'add', '-b', normalized_branch, str(resolved_target), start_ref]


def _resolve_target_path(
    *,
    primary_root: Path,
    branch_name: str,
    raw_path: Optional[str],
) -> Path:
    """Resolve the requested worktree path."""
    token = str(raw_path or '').strip()
    if not token:
        return build_default_task_worktree_path(primary_root, branch_name).resolve()
    candidate = Path(token).expanduser()
    if not candidate.is_absolute():
        candidate = (Path.cwd() / candidate).resolve()
    return candidate.resolve()


def _resolve_start_ref(root: Path, *, expected_branch: str, requested: Optional[str]) -> str:
    """Resolve the start ref used for new task branches."""
    candidate = str(requested or '').strip()
    if candidate:
        if git_ref_exists(root, candidate):
            return candidate
        message = 'Requested base ref does not exist: {0}'.format(candidate)
        raise RuntimeError(message)
    local_ref = 'refs/heads/{0}'.format(expected_branch)
    if git_ref_exists(root, local_ref):
        return expected_branch
    remote_ref = 'origin/{0}'.format(expected_branch)
    if git_ref_exists(root, remote_ref):
        return remote_ref
    message = (
        'Unable to resolve task worktree base ref for {0}; expected local {1} or {2}.'
    ).format(
        expected_branch,
        expected_branch,
        remote_ref,
    )
    raise RuntimeError(message)


def _run_post_create_actions(args: SimpleNamespace, *, worktree_root: Path) -> None:
    """Run optional post-create actions for the new worktree.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.
        worktree_root (Path): Created worktree root.

    Raises:
        RuntimeError: If one explicit post-create action fails.
    """
    if bool(getattr(args, 'ide_apply', False)):
        _apply_ide_template(worktree_root)
    if not bool(getattr(args, 'open_pycharm', False)):
        return
    launcher = _resolve_pycharm_launcher(getattr(args, 'pycharm_launcher', None))
    _launch_pycharm(launcher=launcher, worktree_root=worktree_root)


def _apply_ide_template(worktree_root: Path) -> None:
    """Apply the tracked IDE template inside one worktree.

    Args:
        worktree_root (Path): Created worktree root.

    Raises:
        RuntimeError: If the IDE template apply command fails.
    """
    command = [sys.executable, '-m', 'scripts.run.run_ide_apply', '--ide-dir', '.idea']
    result = run_command(
        command,
        cwd=worktree_root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to apply PyCharm template in {0}: {1}'.format(
            worktree_root.as_posix(),
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    emit_line('Applied PyCharm template in {0}'.format((worktree_root / '.idea').as_posix()))


def _resolve_pycharm_launcher(raw_launcher: Optional[str]) -> str:
    """Resolve one runnable PyCharm launcher path.

    Args:
        raw_launcher (Optional[str]): Explicit launcher override.

    Returns:
        str: Resolved launcher path or command token.

    Raises:
        RuntimeError: If no launcher can be resolved.
    """
    explicit = _resolve_launcher_token(raw_launcher)
    if explicit:
        return explicit
    for env_name in _PYCHARM_LAUNCHER_ENV_NAMES:
        resolved = _resolve_launcher_token(os.environ.get(env_name))
        if resolved:
            return resolved
    for candidate in _PYCHARM_LAUNCHER_CANDIDATES:
        resolved = find_executable(candidate)
        if resolved:
            return resolved
    for candidate in _iter_windows_launcher_paths():
        if candidate.is_file():
            return str(candidate)
    raise RuntimeError(
        'Unable to resolve a PyCharm launcher. Pass --pycharm-launcher or set '
        'DI_EFFECT_PYCHARM_LAUNCHER/PYCHARM_LAUNCHER.'
    )


def _resolve_launcher_token(raw_launcher: Optional[str]) -> Optional[str]:
    """Resolve one explicit launcher token from option or environment.

    Args:
        raw_launcher (Optional[str]): Explicit launcher candidate.

    Returns:
        Optional[str]: Resolved launcher token when valid.

    Raises:
        RuntimeError: If the candidate is explicit but not runnable.
    """
    token = str(raw_launcher or '').strip()
    if not token:
        return None
    candidate = Path(token).expanduser()
    if candidate.is_file():
        return str(candidate.resolve())
    resolved = find_executable(token)
    if resolved:
        return resolved
    message = 'Requested PyCharm launcher was not found: {0}'.format(token)
    raise RuntimeError(message)


def _iter_windows_launcher_paths() -> Iterable[Path]:
    """Yield common Windows PyCharm launcher install paths.

    Returns:
        Iterable[Path]: Candidate launcher paths.
    """
    if not sys.platform.startswith('win'):
        return ()
    patterns = (
        ('LOCALAPPDATA', 'Programs/PyCharm*/bin/pycharm64.exe'),
        ('LOCALAPPDATA', 'Programs/PyCharm*/bin/pycharm.exe'),
        ('ProgramFiles', 'JetBrains/PyCharm*/bin/pycharm64.exe'),
        ('ProgramFiles', 'JetBrains/PyCharm*/bin/pycharm.exe'),
        ('ProgramFiles(x86)', 'JetBrains/PyCharm*/bin/pycharm64.exe'),
        ('ProgramFiles(x86)', 'JetBrains/PyCharm*/bin/pycharm.exe'),
    )
    candidates: List[Path] = []
    for env_name, pattern in patterns:
        base = str(os.environ.get(env_name, '') or '').strip()
        if not base:
            continue
        candidates.extend(sorted(Path(base).glob(pattern), reverse=True))
    return tuple(candidates)


def _launch_pycharm(*, launcher: str, worktree_root: Path) -> None:
    """Launch PyCharm for the created worktree.

    Args:
        launcher (str): Resolved launcher command.
        worktree_root (Path): Created worktree root.

    Raises:
        RuntimeError: If the launcher command cannot be started.
    """
    try:
        subprocess.Popen(  # noqa: S603
            [launcher, str(worktree_root)],
            cwd=str(worktree_root),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError as exc:
        message = 'Failed to launch PyCharm from {0}: {1}'.format(
            launcher,
            str(exc),
        )
        raise RuntimeError(message) from exc
    emit_line('Opened PyCharm for {0}'.format(worktree_root.as_posix()))


def _assert_branch_not_active(worktrees: Iterable[WorktreeInfo], branch_name: str) -> None:
    """Reject task branches already checked out in another worktree."""
    for worktree in worktrees:
        if worktree.branch != branch_name:
            continue
        message = 'Task branch {0} is already checked out at {1}.'.format(
            branch_name,
            worktree.path.as_posix(),
        )
        raise RuntimeError(message)


def _assert_target_path_available(worktrees: Iterable[WorktreeInfo], target_path: Path) -> None:
    """Reject target paths that would overwrite existing worktrees or files."""
    for worktree in worktrees:
        if worktree.path.resolve() == target_path:
            message = 'Target worktree path is already in use: {0}.'.format(target_path.as_posix())
            raise RuntimeError(message)
    if not target_path.exists():
        return
    if target_path.is_dir() and not any(target_path.iterdir()):
        return
    message = 'Target worktree path already exists and is not empty: {0}.'.format(
        target_path.as_posix()
    )
    raise RuntimeError(message)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
