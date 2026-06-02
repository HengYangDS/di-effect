"""Root-artifact CLI.

Responsibility: fail when repo-root artifacts or tracked-under-ignored drift violate hygiene.
Usage: invoke via `di-effect repo check artifacts root`.
Boundary: root-artifact collection and reporting only; policy data stays in package helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
from pathlib import Path
from typing import Annotated

from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.process.changed_scope import is_volatile_chat_handoff_artifact_path
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.host_env.contract import DEFAULT_ALLOWED_REPO_ROOT_UV_TOOL_COMMANDS
from di_effect_tooling.repo.host_env.contract import DEFAULT_FORBIDDEN_REPO_ROOT_UV_PROJECT_COMMANDS
from di_effect_tooling.repo.host_env.contract import load_host_env_contract
from di_effect_tooling.repo.policy.checks.artifacts.root.artifacts import ROOT_ARTIFACTS
from di_effect_tooling.repo.policy.checks.artifacts.root.artifacts import ROOT_GLOBS
from di_effect_tooling.repo.policy.checks.artifacts.root.artifacts import (
    ROOT_MEMORY_PLACEHOLDER_GLOBS,
)
from di_effect_tooling.repo.policy.checks.artifacts.root.artifacts import (
    ROOT_PRESERVE_FIRST_ARTIFACTS,
)
from di_effect_tooling.repo.policy.checks.artifacts.root.artifacts import ROOT_SQLITE_GLOBS
from di_effect_tooling.repo.policy.checks.artifacts.root.layout import REPO_ROOT_ALLOWED_DIRS
from di_effect_tooling.repo.policy.checks.artifacts.root.layout import (
    REPO_ROOT_LOCAL_HOST_STATE_DIRS,
)
from di_effect_tooling.repo.policy.checks.artifacts.root.layout import (
    REPO_ROOT_LOCAL_RUNTIME_EXCEPTION_DIRS,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from repo_path_bootstrap import cleanup_root_pycache
from repo_path_bootstrap import is_transient_root_pycache

# ============================================================================
# Types and Constants
# ============================================================================

_PRESERVE_FIRST_ROOT_ARTIFACTS = frozenset(ROOT_PRESERVE_FIRST_ARTIFACTS)
_ROOT_UV_PROJECT_RESIDUE = frozenset({'.venv', 'venv', 'uv.lock'})
_NOTICE_PREVIEW_LIMIT = 3
_TRACKED_IGNORED_GIT_ARGS = ('git', 'ls-files', '-ci', '--exclude-standard')
_UNSTAGE_TRACKED_PATH_GIT_ARGS = ('git', 'rm', '--cached', '--quiet', '--')
_HOST_ENV_APPLY_COMMAND = build_command_plane_tool_text('env.apply')
_HOST_ENV_PYTHON_ENSURE_COMMAND = build_command_plane_tool_text('env.python', '--ensure')
_WORKSPACE_IDE_APPLY_COMMAND = build_command_plane_tool_text(
    'workspace.ide.apply',
    '--ide-dir',
    '.idea',
)
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.artifacts.root')
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Fail when repo-root artifacts or tracked-under-ignored drift violate hygiene.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Run the root-artifact hygiene check."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_root_artifact_check(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_root_artifact_check(_args: object) -> int:
    root = repo_root()
    offenders = _collect_root_artifacts(root)
    hard_fail, deferred = _split_offenders(offenders)
    try:
        tracked_ignored = _collect_tracked_ignored_paths(root)
    except RuntimeError as exc:
        return emit_issue_check_outcome(
            'Root artifact check',
            issues=['unable to audit tracked-under-ignored paths'],
            hint=str(exc),
        )
    cleaned_tracked_ignored, tracked_ignored = _auto_unstage_volatile_chat_handoffs(
        tracked_ignored,
        root,
    )
    if hard_fail or tracked_ignored:
        return emit_issue_check_outcome(
            'Root artifact check',
            issues=_render_failure_issues(hard_fail, tracked_ignored, root),
            hint=_combined_failure_hint(hard_fail, tracked_ignored, root),
        )
    if cleaned_tracked_ignored:
        emit_check_notice(
            'Root artifact check',
            notice=_volatile_chat_handoff_notice(cleaned_tracked_ignored, root),
        )
    if deferred:
        emit_check_notice('Root artifact check', notice=_deferred_notice(deferred, root))
        return 0
    return emit_issue_check_outcome('Root artifact check', issues=())


def _collect_root_artifacts(root: Path) -> list[Path]:
    patterns = (
        list(ROOT_ARTIFACTS)
        + list(ROOT_GLOBS)
        + list(ROOT_SQLITE_GLOBS)
        + list(ROOT_MEMORY_PLACEHOLDER_GLOBS)
        + list(ROOT_PRESERVE_FIRST_ARTIFACTS)
    )
    offenders = {
        path.relative_to(root).as_posix(): path for path in iter_paths_by_root_glob(root, patterns)
    }
    for path in _collect_unregistered_hidden_root_dirs(root):
        offenders.setdefault(path.relative_to(root).as_posix(), path)
    return [offenders[label] for label in sorted(offenders)]


def _collect_tracked_ignored_paths(root: Path) -> list[Path]:
    result = run_command(
        list(_TRACKED_IGNORED_GIT_ARGS),
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding='utf-8',
    )
    if command_exit_code(result) != 0:
        stderr = str(result.stderr or '').strip()
        raise RuntimeError(stderr or 'git ls-files -ci --exclude-standard failed')
    offenders = {}
    for raw_line in str(result.stdout or '').splitlines():
        label = raw_line.strip().replace('\\', '/')
        if not label:
            continue
        offenders.setdefault(label, root / label)
    return [offenders[label] for label in sorted(offenders)]


def _is_volatile_chat_handoff(path: Path, root: Path) -> bool:
    return is_volatile_chat_handoff_artifact_path(path.relative_to(root).as_posix())


def _auto_unstage_volatile_chat_handoffs(
    paths: list[Path],
    root: Path,
) -> tuple[list[Path], list[Path]]:
    cleaned: list[Path] = []
    remaining: list[Path] = []
    for path in paths:
        if not _is_volatile_chat_handoff(path, root):
            remaining.append(path)
            continue
        rel = path.relative_to(root).as_posix()
        result = run_command(
            [*_UNSTAGE_TRACKED_PATH_GIT_ARGS, rel],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding='utf-8',
        )
        if command_exit_code(result) == 0:
            cleaned.append(path)
            continue
        remaining.append(path)
    return cleaned, remaining


def _collect_unregistered_hidden_root_dirs(root: Path) -> list[Path]:
    try:
        entries = sorted(root.iterdir(), key=lambda item: item.name)
    except OSError:
        return []

    allowed_hidden_dirs = {
        '.git',
        *[name for name in REPO_ROOT_ALLOWED_DIRS if name.startswith('.')],
        *REPO_ROOT_LOCAL_RUNTIME_EXCEPTION_DIRS,
        *REPO_ROOT_LOCAL_HOST_STATE_DIRS,
    }
    offenders = []
    for entry in entries:
        if not entry.is_dir():
            continue
        if not entry.name.startswith('.'):
            continue
        if entry.name in allowed_hidden_dirs:
            continue
        offenders.append(entry)
    return offenders


def _is_locked_memory_placeholder(path: Path) -> bool:
    if 'MEMORY_DB_PATH' not in path.name:
        return False
    if os.name != 'nt':
        return False
    try:
        with path.open('rb+'):
            return False
    except PermissionError:
        return True
    except OSError:
        return False


def _split_offenders(offenders: list[Path]) -> tuple[list[Path], list[Path]]:
    hard_fail: list[Path] = []
    deferred: list[Path] = []
    for path in offenders:
        if _is_locked_memory_placeholder(path):
            deferred.append(path)
            continue
        if is_transient_root_pycache(path):
            if cleanup_root_pycache(path.parent):
                continue
            deferred.append(path)
            continue
        hard_fail.append(path)
    return hard_fail, deferred


def _deferred_notice(paths: list[Path], root: Path) -> str:
    labels = [path.relative_to(root).as_posix() for path in paths]
    preview = ', '.join(labels[:_NOTICE_PREVIEW_LIMIT])
    if len(labels) > _NOTICE_PREVIEW_LIMIT:
        preview = f'{preview}, +{len(labels) - _NOTICE_PREVIEW_LIMIT} more'
    return (
        f'deferred {len(labels)} transient or locked root artifact(s): {preview}; '
        'rerun after startup or lock holder exits'
    )


def _volatile_chat_handoff_notice(paths: list[Path], root: Path) -> str:
    labels = [path.relative_to(root).as_posix() for path in paths]
    preview = ', '.join(labels[:_NOTICE_PREVIEW_LIMIT])
    if len(labels) > _NOTICE_PREVIEW_LIMIT:
        preview = f'{preview}, +{len(labels) - _NOTICE_PREVIEW_LIMIT} more'
    return (
        f'removed {len(labels)} volatile host chat handoff artifact(s) from the index: {preview}; '
        'kept local handoff file(s) on disk'
    )


def _failure_hint(paths: list[Path], root: Path) -> str:
    preserve_first = sorted(
        {
            path.relative_to(root).as_posix()
            for path in paths
            if path.relative_to(root).as_posix() in _PRESERVE_FIRST_ROOT_ARTIFACTS
        }
    )
    if preserve_first:
        preview = ', '.join(preserve_first)
        return (
            'preserve hidden IDE state first: run '
            f'`di-effect repo workspace recover-ide-shelf` to archive/apply {preview} into the '
            'correct task worktree, then delete it explicitly; RUN-51 skips preserve-first '
            'artifacts'
        )
    if _contains_root_uv_project_residue(paths, root):
        return _root_uv_project_residue_hint(root)
    return 'use var/ and RUN-51 to clean root artifacts'


def _tracked_ignored_hint(paths: list[Path], root: Path) -> str:
    labels = {path.relative_to(root).as_posix() for path in paths}
    if any(label == 'var' or label.startswith('var/') or '/var/' in label for label in labels):
        return (
            'tracked-under-ignored paths violate the repo contract: local artifact roots such as '
            '`var/` must never be tracked; remove them from the index with '
            '`git rm --cached -- <path>` and fix the producer if they keep restaging'
        )
    return (
        'tracked-under-ignored paths mean the ignore policy and versioned contract disagree: '
        'remove local/runtime paths from the index with `git rm --cached -- <path>`, or stop '
        'ignoring them when the files are reviewable repo artifacts'
    )


def _render_failure_issues(
    root_artifacts: list[Path],
    tracked_ignored: list[Path],
    root: Path,
) -> list[str]:
    issues = [path.relative_to(root).as_posix() for path in root_artifacts]
    issues.extend(
        f'tracked-under-ignored: {path.relative_to(root).as_posix()}' for path in tracked_ignored
    )
    return issues


def _combined_failure_hint(
    root_artifacts: list[Path],
    tracked_ignored: list[Path],
    root: Path,
) -> str:
    hints = []
    if root_artifacts:
        hints.append(_failure_hint(root_artifacts, root))
    if tracked_ignored:
        hints.append(_tracked_ignored_hint(tracked_ignored, root))
    return '; '.join(hints)


def _contains_root_uv_project_residue(paths: list[Path], root: Path) -> bool:
    return any(path.relative_to(root).as_posix() in _ROOT_UV_PROJECT_RESIDUE for path in paths)


def _root_uv_project_residue_hint(root: Path) -> str:
    allowed_commands, forbidden_commands = _root_uv_command_policy(root)
    return (
        f'repo root is a pixi-governed host-env entry surface: do not run {_format_command_list(forbidden_commands)} at repo root because '
        'those uv project-mode commands materialize `.venv` and `uv.lock`; use '
        f'`{_HOST_ENV_APPLY_COMMAND}` or `{_HOST_ENV_PYTHON_ENSURE_COMMAND}` for the canonical interpreter, keep '
        f'root uv usage to tool/requirements flows such as {_format_command_list(allowed_commands)}, and rerun '
        f'`{_WORKSPACE_IDE_APPLY_COMMAND}` if PyCharm recreated the residue'
    )


def _root_uv_command_policy(root: Path) -> tuple[tuple[str, ...], tuple[str, ...]]:
    try:
        contract = load_host_env_contract(root)
    except (OSError, RuntimeError, TypeError, ValueError):
        return (
            DEFAULT_ALLOWED_REPO_ROOT_UV_TOOL_COMMANDS,
            DEFAULT_FORBIDDEN_REPO_ROOT_UV_PROJECT_COMMANDS,
        )
    return (
        contract.allowed_repo_root_uv_tool_commands,
        contract.forbidden_repo_root_uv_project_commands,
    )


def _format_command_list(commands: tuple[str, ...]) -> str:
    return ', '.join(f'`{command}`' for command in commands)


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
