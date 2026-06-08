"""Canonical public wrapper for the official OpenSpec CLI.

Responsibility: expose the official OpenSpec lifecycle surface through the repo public command plane.
Usage: invoke via `di-effect repo openspec official ...`.
Boundary: command discovery and passthrough only; OpenSpec remains the lifecycle semantic authority.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Sequence
from pathlib import Path

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.output import emit_passthrough
from di_effect_tooling.cli.runtime.entrypoint import report_cli_error
from di_effect_tooling.docs.normalize.markdown.line_breaks import normalize_markdown_line_breaks
from di_effect_tooling.process.commands.discovery import resolve_openspec_command
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.openspec_change.model.tasks_status import normalize_openspec_tasks_state
from di_effect_tooling.repo.openspec_spec.archive_identity import canonical_archive_dir_name
from di_effect_tooling.repo.openspec_spec.cli.archive.preservation import capture_live_spec_texts
from di_effect_tooling.repo.openspec_spec.cli.archive.preservation import (
    preserve_archived_modified_requirement_scenarios,
)
from di_effect_tooling.repo.openspec_spec.cli.archive.preservation import (
    read_active_change_delta_texts,
)
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_LOCAL_HELP_TEMPLATE = """Usage: {command_name} [OFFICIAL_ARGS]...

Canonical command-plane passthrough for the official OpenSpec CLI.

Examples:
  {command_name} list
  {command_name} validate --changes
  {command_name} help

Use `{command_name} help` for the upstream OpenSpec help output.
"""
_OFFICIAL_ARCHIVE_COMMAND = 'archive'
_LIVE_SPEC_DIFF_TOOL_ID = 'repo.openspec.check.live-spec-diff'

# ============================================================================
# Private Helpers
# ============================================================================


def _is_local_help_request(args: Sequence[str]) -> bool:
    return not args or tuple(args) in {('--help',), ('-h',)}


def _is_archive_invocation(args: Sequence[str]) -> bool:
    return bool(args) and args[0] == _OFFICIAL_ARCHIVE_COMMAND


def _archive_change_id(args: Sequence[str]) -> str:
    if not _is_archive_invocation(args):
        return ''
    for token in args[1:]:
        if not token.startswith('-'):
            return token
    return ''


def _emit_command_output(result: object) -> None:
    stdout = command_stdout(result)
    stderr = command_stderr(result)
    if stdout:
        emit_passthrough(stdout, stream=sys.stdout, end='' if stdout.endswith('\n') else '\n')
    if stderr:
        emit_passthrough(stderr, stream=sys.stderr, end='' if stderr.endswith('\n') else '\n')


def _archive_dirs(root: Path) -> frozenset[Path]:
    archive_root = root / 'openspec' / 'changes' / 'archive'
    if not archive_root.is_dir():
        return frozenset()
    return frozenset(path for path in archive_root.iterdir() if path.is_dir())


def _normalize_new_archive_dir_names(
    root: Path, *, before_dirs: frozenset[Path]
) -> tuple[Path, ...]:
    changed_paths: list[Path] = []
    for archive_dir in sorted(_archive_dirs(root) - before_dirs):
        canonical_name = canonical_archive_dir_name(archive_dir.name)
        if canonical_name == archive_dir.name:
            continue
        target = archive_dir.with_name(canonical_name)
        if target.exists():
            raise RuntimeError(
                'cannot normalize OpenSpec archive directory '
                f'{_rel(root, archive_dir)} to {_rel(root, target)}: target already exists'
            )
        archive_dir.rename(target)
        changed_paths.append(target)
    return tuple(changed_paths)


def _normalize_new_archive_markdown(
    root: Path, *, before_dirs: frozenset[Path]
) -> tuple[Path, ...]:
    changed_paths: list[Path] = []
    for archive_dir in sorted(_archive_dirs(root) - before_dirs):
        for path in sorted(archive_dir.rglob('*.md')):
            try:
                text = read_text(path, encoding='utf-8')
            except OSError:
                continue
            normalized, changed = normalize_markdown_line_breaks(text)
            if not changed:
                continue
            write_text_path(path, normalized, encoding='utf-8', newline='\n')
            changed_paths.append(path)
    return tuple(changed_paths)


def _normalize_new_archive_tasks_state(
    root: Path, *, before_dirs: frozenset[Path]
) -> tuple[Path, ...]:
    changed_paths: list[Path] = []
    for archive_dir in sorted(_archive_dirs(root) - before_dirs):
        tasks_path = archive_dir / 'tasks.md'
        if not tasks_path.is_file():
            continue
        try:
            text = read_text(tasks_path, encoding='utf-8')
        except OSError:
            continue
        normalized, changed = normalize_openspec_tasks_state(text, state='archived')
        if not changed:
            continue
        write_text_path(tasks_path, normalized, encoding='utf-8', newline='\n')
        changed_paths.append(tasks_path)
    return tuple(changed_paths)


def _run_live_spec_diff_guard(root: Path) -> int:
    try:
        command = build_required_command_plane_tool_command(_LIVE_SPEC_DIFF_TOOL_ID)
    except RuntimeError as exc:
        return report_cli_error(str(exc))
    try:
        result = run_command(
            command,
            cwd=root,
            capture_output=True,
            check=False,
        )
    except OSError as exc:
        return report_cli_error(f'Failed to execute OpenSpec live-spec diff guard: {exc}')
    _emit_command_output(result)
    return command_exit_code(result)


def _rel(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


# ============================================================================
# Main
# ============================================================================


def main(
    args: Sequence[str],
    *,
    command_name: str = build_command_plane_tool_text('repo.openspec.official'),
) -> int:
    """Run the official OpenSpec CLI through the canonical repo command plane."""
    trailing = [str(token).strip() for token in args if str(token).strip()]
    if _is_local_help_request(trailing):
        emit_passthrough(
            _LOCAL_HELP_TEMPLATE.format(command_name=command_name),
            stream=sys.stdout,
            end='',
        )
        return 0
    root = repo_root()
    archive_invocation = _is_archive_invocation(trailing)
    archive_change_id = _archive_change_id(trailing)
    live_spec_snapshot = capture_live_spec_texts(root) if archive_invocation else {}
    archive_dirs_before = _archive_dirs(root) if archive_invocation else frozenset()
    delta_texts = (
        read_active_change_delta_texts(root=root, change_id=archive_change_id)
        if archive_invocation
        else ()
    )
    try:
        command = [*resolve_openspec_command(strict_powershell_host=True), *trailing]
    except RuntimeError as exc:
        return report_cli_error(str(exc))
    try:
        result = run_command(
            command,
            cwd=root,
            capture_output=True,
            check=False,
        )
    except OSError as exc:
        return report_cli_error(f'Failed to execute official OpenSpec CLI: {exc}')

    _emit_command_output(result)
    exit_code = command_exit_code(result)
    if exit_code != 0 or not archive_invocation:
        return exit_code
    preserve_archived_modified_requirement_scenarios(
        root=root,
        before_texts=live_spec_snapshot,
        delta_texts=delta_texts,
    )
    try:
        _normalize_new_archive_dir_names(root, before_dirs=archive_dirs_before)
    except RuntimeError as exc:
        return report_cli_error(str(exc))
    _normalize_new_archive_tasks_state(root, before_dirs=archive_dirs_before)
    _normalize_new_archive_markdown(root, before_dirs=archive_dirs_before)
    return _run_live_spec_diff_guard(root)
