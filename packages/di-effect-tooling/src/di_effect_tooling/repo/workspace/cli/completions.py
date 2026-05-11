"""Generate shell completion scripts for repo CLI apps.

Responsibility: Render completion artifacts from canonical package-owned command surfaces.
Usage: Run through ``di-effect repo workspace completions`` or completion freshness checks.
Boundary: Completion rendering and artifact sync only; command ownership stays in concrete modules.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import io
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from contextlib import redirect_stdout
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.runtime.parallel import available_cpu_count
from di_effect_tooling.cli.metadata.inventory.build import build_cli_inventory
from di_effect_tooling.cli.metadata.inventory.discovery import is_completion_cli_command_source
from di_effect_tooling.cli.metadata.inventory.entry import CliEntry
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import click
from di_effect_tooling.cli.runtime_support.entrypoint import get_typer_command
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.process.commands.discovery import resolve_windows_powershell_host
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.repo.artifact_defaults import CANONICAL_COMPLETION_SHELLS
from di_effect_tooling.repo.artifact_defaults import COMPLETIONS_ARTIFACTS_ROOT
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_sys_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Bootstrap
# ============================================================================

ROOT_COMPLETION_ENTRY = CliEntry(
    command=COMMAND_PLANE_PUBLIC_ENTRYPOINT,
    purpose=f'Public {COMMAND_PLANE_PUBLIC_ENTRYPOINT} command plane.',
    source='di_effect_cli.doctor',
)
ROOT_BASH_COMPLETION = """\

_di_effect_completion() {
    local IFS=$'
'
    COMPREPLY=( $( env COMP_WORDS="${COMP_WORDS[*]}" \\
                   COMP_CWORD=$COMP_CWORD \\
                   _DI_EFFECT_COMPLETE=complete_bash $1 ) )
    return 0
}

complete -o default -F _di_effect_completion di-effect

"""

# ============================================================================
# Types and Constants
# ============================================================================

SHELL_SUFFIXES = {
    'bash': 'bash',
    'zsh': 'zsh',
    'fish': 'fish',
    'powershell': 'ps1',
}
COMPLETION_RENDER_LOCK = threading.Lock()
get_command = get_typer_command

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate shell completions for CLI apps.', add_completion=False)

OUTPUT_DIR_OPTION = typer.Option(
    COMPLETIONS_ARTIFACTS_ROOT,
    '--output-dir',
    help='Output directory.',
)

SHELLS_OPTION = typer.Option(
    None,
    '--shell',
    help='Shells to generate (repeat or comma-separated).',
)

CHECK_OPTION = check_option(help_text='Check without writing files.')

JOBS_OPTION = typer.Option(
    None,
    '--jobs',
    help='Parallel worker count for completion rendering.',
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='CLI command source files or directories to limit completion generation.',
)


@app.command()
def run(
    ctx: typer.Context,
    output_dir: str = OUTPUT_DIR_OPTION,
    shells: Optional[List[str]] = SHELLS_OPTION,
    check: bool = CHECK_OPTION,
    jobs: Optional[int] = JOBS_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate or check shell completion artifacts."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Public API
# ============================================================================


def normalize_targets(root: Path, paths: List[Path]) -> Tuple[List[Tuple[str, bool]], bool]:
    """Normalize explicit completion source targets."""
    targets: List[Tuple[str, bool]] = []
    include_cli_package = False
    for raw in paths:
        path = raw if raw.is_absolute() else (root / raw).resolve()
        if not path.exists():
            continue
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if rel == 'packages/di-effect-cli' or rel.startswith('packages/di-effect-cli/'):
            include_cli_package = True
        if path.is_dir():
            targets.append((rel.rstrip('/') + '/', True))
            continue
        targets.append((rel, False))
    return targets, include_cli_package


# ============================================================================
# Private Helpers
# ============================================================================


def _run_generation(
    *,
    output_dir: str,
    shells: Optional[List[str]] = None,
    check: bool = False,
    jobs: Optional[int] = None,
    paths: Optional[List[Path]] = None,
) -> int:
    return _run(
        RuntimeNamespace(
            output_dir=output_dir,
            shells=shells,
            check=check,
            jobs=jobs,
            paths=list(paths or []),
        )
    )


def _run(args: object) -> int:
    root = repo_root()
    apply_sys_path(root)
    resolved_shells, shell_code = _resolve_shells(getattr(args, 'shells', None))
    if resolved_shells is None:
        return shell_code
    entries = _build_completion_entries(root, list(getattr(args, 'paths', []) or []))
    if not entries:
        emit_line('No CLI entries selected for completion generation.', file=sys.stderr)
        return 2
    output_root = (root / str(getattr(args, 'output_dir', COMPLETIONS_ARTIFACTS_ROOT))).resolve()
    pending, errors = _collect_completions(
        root,
        entries,
        resolved_shells,
        output_root,
        _resolve_jobs(len(entries), getattr(args, 'jobs', None)),
    )
    if errors:
        for error in errors:
            emit_line(error, file=sys.stderr)
        return 1
    if bool(getattr(args, 'check', False)):
        return _check_pending(pending, output_root)
    _write_pending(pending, output_root)
    return 0


def _normalize_shells(values: Optional[List[str]]) -> List[str]:
    if not values:
        return list(CANONICAL_COMPLETION_SHELLS)
    tokens: List[str] = []
    for raw in values:
        if not raw:
            continue
        tokens.extend(part.strip() for part in str(raw).split(',') if part.strip())
    return sorted(set(tokens))


def _resolve_shells(values: Optional[List[str]]) -> Tuple[Optional[List[str]], int]:
    explicit = values is not None
    shells = _normalize_shells(values)
    invalid = [shell for shell in shells if shell not in SHELL_SUFFIXES]
    if invalid:
        emit_line(f'Unsupported shells: {", ".join(sorted(invalid))}', file=sys.stderr)
        return None, 2
    if explicit:
        unavailable = [shell for shell in shells if not _shell_available(shell)]
        if unavailable:
            emit_line(f'Shell not available: {", ".join(sorted(unavailable))}', file=sys.stderr)
            return None, 2
        return shells, 0
    available = [shell for shell in shells if _shell_available(shell)]
    if not available:
        emit_line('No supported shells available for completion generation.', file=sys.stderr)
        return None, 2
    return available, 0


def _shell_available(shell: str) -> bool:
    if shell in {'bash', 'zsh', 'fish'}:
        return _shell_command_ok(shell)
    if shell == 'powershell':
        return resolve_windows_powershell_host(required=False) is not None
    return False


def _shell_command_ok(command: str) -> bool:
    exe = find_executable(command)
    if exe is None:
        return False
    try:
        result = run_command([exe, '--version'], capture_output=True)
    except OSError:
        return False
    return command_ok(result)


def _resolve_jobs(entry_count: int, requested: Optional[int]) -> int:
    if entry_count <= 1:
        return 1
    value = requested
    if value is None:
        raw = os.environ.get('DI_EFFECT_COMPLETIONS_JOBS')
        if raw:
            try:
                value = int(raw)
            except ValueError:
                value = None
    if value is None:
        value = min(available_cpu_count(), 4)
    return min(max(int(value), 1), entry_count)


def _build_completion_entries(root: Path, paths: List[Path]) -> List[CliEntry]:
    entries = build_cli_inventory(root)
    if not paths:
        return _root_completion_entries(entries)
    targets, include_cli_package = normalize_targets(root, paths)
    if not targets and not include_cli_package:
        return entries
    filtered: List[CliEntry] = []
    for entry in entries:
        if entry.source == 'di_effect_cli.doctor':
            if include_cli_package:
                filtered.append(entry)
            continue
        for target, is_dir in targets:
            if is_dir and entry.source.startswith(target):
                filtered.append(entry)
                break
            if not is_dir and entry.source == target:
                filtered.append(entry)
                break
    return filtered


def _root_completion_entries(entries: List[CliEntry]) -> List[CliEntry]:
    for entry in entries:
        if (
            entry.source == ROOT_COMPLETION_ENTRY.source
            or entry.command.strip() == COMMAND_PLANE_PUBLIC_ENTRYPOINT
        ):
            return [entry]
    return [ROOT_COMPLETION_ENTRY]


def _prog_name_from_entry(command: str, source: str) -> str:
    if command.strip().startswith(COMMAND_PLANE_PUBLIC_ENTRYPOINT):
        return COMMAND_PLANE_PUBLIC_ENTRYPOINT
    return _sanitize_slug(source)


def _sanitize_slug(value: str) -> str:
    cleaned = value.replace('/', '-').replace('\\', '-').replace('.py', '')
    cleaned = cleaned.replace('_', '-')
    return cleaned.strip('-')


def _complete_var(prog_name: str) -> str:
    token = prog_name.replace('-', '_').upper()
    return f'_{token}_COMPLETE'


def _load_app(root: Path, command: str, source: str) -> object:
    if (
        command.strip().startswith(COMMAND_PLANE_PUBLIC_ENTRYPOINT)
        or source == 'di_effect_cli.doctor'
    ):
        module = importlib.import_module('di_effect_cli.doctor.runtime.app')
        build_app = getattr(module, 'build_app', None)
        if not callable(build_app):
            raise AttributeError('di_effect_cli.doctor.runtime.app does not define build_app')
        return build_app()
    path = root / source
    return _load_script_app(path)


def _load_script_app(path: Path) -> object:
    module_name = 'completion_' + _sanitize_slug(str(path))
    spec = importlib.util.spec_from_file_location(module_name, str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f'Unable to load {path}')
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    loaded_app = getattr(module, 'app', None)
    if loaded_app is None:
        raise AttributeError(f'{path} does not define app')
    return loaded_app


def _render_completion(app_obj: object, shell: str, prog_name: str) -> str:
    if prog_name == 'di-effect' and shell == 'bash':
        return ROOT_BASH_COMPLETION
    command = get_command(app_obj)
    complete_var = _complete_var(prog_name)
    with COMPLETION_RENDER_LOCK:
        buf = io.BytesIO()
        wrapper = io.TextIOWrapper(buf, encoding='utf-8', line_buffering=True)
        with redirect_stdout(wrapper):
            click.shell_completion.shell_complete(
                command,
                {},
                prog_name,
                complete_var,
                f'{shell}_source',
            )
        wrapper.flush()
        return buf.getvalue().decode('utf-8')


def _collect_entry_pending(
    root: Path,
    entry: CliEntry,
    prog_name: str,
    shells: List[str],
    output_root: Path,
) -> Tuple[List[Tuple[Path, str]], List[str]]:
    pending: List[Tuple[Path, str]] = []
    errors: List[str] = []
    try:
        app_obj = _load_app(root, entry.command, entry.source)
    except (AttributeError, ImportError, OSError, TypeError, ValueError) as exc:
        errors.append(f'Failed to load {entry.command}: {exc}')
        return pending, errors
    for shell in shells:
        suffix = SHELL_SUFFIXES[shell]
        pending.append(
            (
                output_root / shell / f'{prog_name}.{suffix}',
                _render_completion(app_obj, shell, prog_name),
            )
        )
    return pending, errors


def _collect_completions(
    root: Path,
    entries: List[CliEntry],
    shells: List[str],
    output_root: Path,
    jobs: int,
) -> Tuple[List[Tuple[Path, str]], List[str]]:
    pending: List[Tuple[Path, str]] = []
    errors: List[str] = []
    seen_prog_names = set()
    work: List[Tuple[CliEntry, str]] = []
    for entry in entries:
        if entry.source != 'di_effect_cli.doctor':
            source_path = root / entry.source
            if source_path.suffix == '.py' and not is_completion_cli_command_source(source_path):
                continue
        prog_name = _prog_name_from_entry(entry.command, entry.source)
        if prog_name == 'di-effect' and prog_name in seen_prog_names:
            continue
        seen_prog_names.add(prog_name)
        work.append((entry, prog_name))
    if jobs <= 1:
        for entry, prog_name in work:
            entry_pending, entry_errors = _collect_entry_pending(
                root, entry, prog_name, shells, output_root
            )
            pending.extend(entry_pending)
            errors.extend(entry_errors)
        return pending, errors
    results: List[Tuple[int, List[Tuple[Path, str]], List[str]]] = []
    with ThreadPoolExecutor(max_workers=jobs) as executor:
        future_map = {
            executor.submit(
                _collect_entry_pending, root, entry, prog_name, shells, output_root
            ): idx
            for idx, (entry, prog_name) in enumerate(work)
        }
        for future in as_completed(future_map):
            idx = future_map[future]
            try:
                entry_pending, entry_errors = future.result()
            except (
                AttributeError,
                ImportError,
                OSError,
                RuntimeError,
                TypeError,
                ValueError,
            ) as exc:
                entry_pending = []
                entry_errors = [f'Failed to load {work[idx][0].command}: {exc}']
            results.append((idx, entry_pending, entry_errors))
    for _, entry_pending, entry_errors in sorted(results, key=lambda item: item[0]):
        pending.extend(entry_pending)
        errors.extend(entry_errors)
    return pending, errors


def _check_pending(pending: List[Tuple[Path, str]], output_root: Path) -> int:
    out_of_date = []
    expected_paths = {path.resolve() for path, _ in pending}
    for path, content in pending:
        try:
            existing = read_text(path, encoding='utf-8')
        except OSError:
            existing = None
        if existing != content:
            out_of_date.append(path)
    out_of_date.extend(_stale_completion_paths(output_root, expected_paths))
    if out_of_date:
        emit_line('Completion scripts are out of date:')
        for path in out_of_date:
            emit_line(f'- {path}')
        return 1
    emit_line('Completion scripts are up to date.')
    return 0


def _write_pending(pending: List[Tuple[Path, str]], output_root: Path) -> None:
    expected_paths = {path.resolve() for path, _ in pending}
    for path, content in pending:
        write_text(path, content, encoding='utf-8', newline='\n', ensure_parent=True)
    for path in _stale_completion_paths(output_root, expected_paths):
        path.unlink()
        _remove_empty_dir(path.parent)
    emit_line(f'Wrote {len(pending)} completion script(s) to {output_root}')


def _stale_completion_paths(output_root: Path, expected_paths: set) -> List[Path]:
    if not output_root.exists():
        return []
    stale = []
    for path in sorted(output_root.rglob('*')):
        if not path.is_file() or path.resolve() in expected_paths:
            continue
        if path.name.startswith('.'):
            continue
        stale.append(path)
    return stale


def _remove_empty_dir(path: Path) -> None:
    try:
        path.rmdir()
    except OSError:
        return


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
