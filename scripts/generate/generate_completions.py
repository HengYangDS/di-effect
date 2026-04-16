"""Generate shell completion scripts for repo CLI apps."""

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
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.inventory import CliEntry
from di_effect_tooling.cli.inventory import is_cli_script
from di_effect_tooling.cli.inventory import iter_cli_scripts
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import click
from di_effect_tooling.cli.runtime import get_typer_command
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.cli.target_paths import normalize_targets
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import resolve_windows_powershell_host
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.completions_artifact_defaults import COMPLETIONS_ARTIFACTS_ROOT
from di_effect_tooling.repo.layout import CLI_PACKAGE
from di_effect_tooling.repo.packages import package_module_path
from di_effect_tooling.repo.pythonpath import apply_sys_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


SHELL_SUFFIXES = {
    'bash': 'bash',
    'zsh': 'zsh',
    'fish': 'fish',
    'powershell': 'ps1',
}

# click.shell_completion.shell_complete writes to process-global sys.stdout.
# Guard rendering so parallel workers cannot interleave captured output.
COMPLETION_RENDER_LOCK = threading.Lock()
# Backward-compatible alias used by tests and legacy monkeypatch points.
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
    None, '--shell', help='Shells to generate (repeat or comma-separated).'
)

CHECK_OPTION = typer.Option(False, '--check', help='Check without writing files.')

JOBS_OPTION = typer.Option(
    None,
    '--jobs',
    help='Parallel worker count for completion rendering.',
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='CLI script files or directories to limit completion generation.',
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
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        output_dir=output_dir,
        shells=shells,
        check=check,
        jobs=jobs,
        paths=paths,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run_generation(
        output_dir=args.output_dir,
        shells=args.shells,
        check=args.check,
        jobs=args.jobs,
        paths=args.paths,
    )


# ============================================================================
# Helpers
# ============================================================================


def _normalize_shells(values: Optional[List[str]]) -> List[str]:
    """Normalize shells."""
    if not values:
        return sorted(SHELL_SUFFIXES.keys())
    tokens: List[str] = []
    for raw in values:
        if not raw:
            continue
        parts = [part.strip() for part in raw.split(',') if part.strip()]
        tokens.extend(parts)
    return sorted(set(tokens))


def _shell_available(shell: str) -> bool:
    """Return shell available."""
    if shell == 'bash':
        return _shell_command_ok('bash')
    if shell == 'zsh':
        return _shell_command_ok('zsh')
    if shell == 'fish':
        return _shell_command_ok('fish')
    if shell == 'powershell':
        return resolve_windows_powershell_host(required=False) is not None
    return False


def _shell_command_ok(command: str) -> bool:
    """Return shell command ok."""
    exe = find_executable(command)
    if exe is None:
        return False
    try:
        result = run_command([exe, '--version'], capture_output=True)
    except OSError:
        return False
    return result.returncode == 0


def _sanitize_slug(value: str) -> str:
    """Return sanitize slug."""
    cleaned = value.replace('/', '-').replace('\\', '-').replace('.py', '')
    cleaned = cleaned.replace('_', '-')
    return cleaned.strip('-')


def _prog_name_from_entry(command: str, source: str) -> str:
    """Build prog name from entry."""
    if command.strip().startswith('di-effect'):
        return 'di-effect'
    return _sanitize_slug(source)


def _complete_var(prog_name: str) -> str:
    """Return complete var."""
    token = prog_name.replace('-', '_').upper()
    return f'_{token}_COMPLETE'


def _load_script_app(path: Path) -> object:
    """Load script app."""
    module_name = 'cli_' + _sanitize_slug(str(path))
    spec = importlib.util.spec_from_file_location(module_name, str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f'Unable to load {path}')
    module = importlib.util.module_from_spec(spec)
    # Dataclass/type-introspection during import expects the module to be
    # visible in sys.modules while decorators execute.
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    app = getattr(module, 'app', None)
    if app is None:
        raise AttributeError(f'{path} does not define app')
    return app


def _load_app(root: Path, command: str, source: str) -> object:
    """Load app."""
    if command.strip().startswith('di-effect'):
        import di_effect_cli.doctor as doctor_module

        return doctor_module._build_app()
    path = root / source
    return _load_script_app(path)


def _render_completion(app: object, shell: str, prog_name: str) -> str:
    """Render completion."""
    command = get_command(app)
    complete_var = _complete_var(prog_name)
    with COMPLETION_RENDER_LOCK:
        # Use BytesIO with TextIOWrapper to support .buffer access by click/plugins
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
        rendered = buf.getvalue().decode('utf-8')
    return _normalize_completion_source(
        shell=shell,
        prog_name=prog_name,
        complete_var=complete_var,
        rendered=rendered,
    )


def _normalize_completion_source(
    *,
    shell: str,
    prog_name: str,
    complete_var: str,
    rendered: str,
) -> str:
    """Return shellcheck-safe completion wrappers for supported shells."""
    if shell == 'bash':
        return _render_bash_completion_source(
            prog_name=prog_name,
            complete_var=complete_var,
        )
    if shell == 'zsh':
        return _render_zsh_completion_source(
            prog_name=prog_name,
            complete_var=complete_var,
        )
    return rendered


def _completion_function_name(prog_name: str) -> str:
    """Return the shell completion function name for one program."""
    return '_' + prog_name.replace('-', '_') + '_completion'


def _render_bash_completion_source(*, prog_name: str, complete_var: str) -> str:
    """Render a shellcheck-safe Bash completion wrapper."""
    function_name = _completion_function_name(prog_name)
    setup_name = function_name + '_setup'
    lines = [
        function_name + '() {',
        "    local IFS=$'\\n'",
        "    local response=''",
        "    local completion=''",
        "    local type=''",
        "    local value=''",
        '',
        '    response="$(',
        '        env \\',
        '            COMP_WORDS="${COMP_WORDS[*]}" \\',
        '            COMP_CWORD="${COMP_CWORD}" \\',
        '            {0}=bash_complete \\'.format(complete_var),
        '            "$1"',
        '    )"',
        '',
        '    for completion in $response; do',
        '        IFS=\',\' read -r type value <<<"$completion"',
        '',
        '        if [[ "$type" == \'dir\' ]]; then',
        '            COMPREPLY=()',
        '            compopt -o dirnames',
        '        elif [[ "$type" == \'file\' ]]; then',
        '            COMPREPLY=()',
        '            compopt -o default',
        '        elif [[ "$type" == \'plain\' ]]; then',
        '            COMPREPLY+=("$value")',
        '        fi',
        '    done',
        '',
        '    return 0',
        '}',
        '',
        setup_name + '() {',
        '    complete -o nosort -F {0} {1}'.format(function_name, prog_name),
        '}',
        '',
        setup_name,
        '',
    ]
    return '\n'.join(lines)


def _render_zsh_completion_source(*, prog_name: str, complete_var: str) -> str:
    """Render a shellcheck-safe Zsh completion wrapper."""
    function_name = _completion_function_name(prog_name)
    lines = [
        '# shellcheck shell=bash disable=SC2154',
        '#compdef {0}'.format(prog_name),
        '',
        function_name + '() {',
        '    local -a completions',
        '    local -a completions_with_descriptions',
        "    local response=''",
        "    local type=''",
        "    local key=''",
        "    local descr=''",
        '',
        '    response="$(',
        '        env \\',
        '            COMP_WORDS="${words[*]}" \\',
        '            COMP_CWORD="$((CURRENT - 1))" \\',
        '            {0}=zsh_complete \\'.format(complete_var),
        '            {0}'.format(prog_name),
        '    )"',
        '',
        '    while IFS= read -r type && IFS= read -r key && IFS= read -r descr; do',
        '        if [[ "$type" == \'plain\' ]]; then',
        '            if [[ "$descr" == \'_\' ]]; then',
        '                completions+=("$key")',
        '            else',
        '                completions_with_descriptions+=("$key:$descr")',
        '            fi',
        '        elif [[ "$type" == \'dir\' ]]; then',
        '            _path_files -/',
        '        elif [[ "$type" == \'file\' ]]; then',
        '            _path_files -f',
        '        fi',
        '    done <<<"$response"',
        '',
        '    if [[ "${#completions_with_descriptions[@]}" -gt 0 ]]; then',
        '        _describe -V unsorted completions_with_descriptions -U',
        '    fi',
        '',
        '    if [[ "${#completions[@]}" -gt 0 ]]; then',
        '        compadd -U -V unsorted -a completions',
        '    fi',
        '}',
        '',
        'if command -v compdef >/dev/null 2>&1; then',
        '    compdef {0} {1}'.format(function_name, prog_name),
        'fi',
        '',
    ]
    return '\n'.join(lines)


def _ensure_sys_path(root: Path) -> None:
    """Ensure sys path."""
    apply_sys_path(root)


def _resolve_shells(values: Optional[List[str]]) -> Tuple[Optional[List[str]], int]:
    """Resolve shells."""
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


def _resolve_jobs(entry_count: int, requested: Optional[int]) -> int:
    """Resolve completion worker count."""
    if entry_count <= 1:
        return 1
    if requested is None:
        env_jobs = os.environ.get('DI_EFFECT_COMPLETIONS_JOBS')
        if env_jobs:
            try:
                requested = int(env_jobs)
            except ValueError:
                requested = None
    if requested is None:
        cpu_count = os.cpu_count() or 1
        requested = min(cpu_count, 4)
    requested = max(requested, 1)
    return min(requested, entry_count)


def _run_generation(
    *,
    output_dir: str,
    shells: Optional[List[str]] = None,
    check: bool = False,
    jobs: Optional[int] = None,
    paths: Optional[List[Path]] = None,
) -> int:
    """Run completion generation/checking without CLI option parsing."""
    return _run(
        SimpleNamespace(
            output_dir=output_dir,
            shells=shells,
            check=check,
            jobs=jobs,
            paths=list(paths or []),
        )
    )


def _filter_entries(entries, root: Path, paths: List[Path]) -> List:
    """Filter entries."""
    targets, include_cli_package = normalize_targets(root, paths)
    if not targets and not include_cli_package:
        return entries
    filtered = []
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


def _build_completion_entries(root: Path) -> List[CliEntry]:
    """Build completion entries."""
    entries: List[CliEntry] = []
    for path in iter_cli_scripts(root):
        rel = path.relative_to(root).as_posix()
        module = path.relative_to(root).with_suffix('').as_posix().replace('/', '.')
        command = f'python -m {module}'
        entries.append(CliEntry(command=command, purpose='', source=rel))
    doctor_path = package_module_path(CLI_PACKAGE, root) / 'doctor.py'
    if doctor_path.exists():
        entries.append(
            CliEntry(command='di-effect doctor', purpose='', source='di_effect_cli.doctor')
        )
        entries.append(
            CliEntry(command='di-effect init', purpose='', source='di_effect_cli.doctor')
        )
    entries.sort(key=lambda item: item.command)
    return entries


def _build_completion_entries_for_paths(root: Path, paths: List[Path]) -> List[CliEntry]:
    """Build completion entries only for explicitly targeted CLI paths."""
    targets, include_cli_package = normalize_targets(root, paths)
    files: List[Path] = []
    seen = set()
    for target, is_dir in targets:
        target_path = (root / target).resolve()
        is_python_file = target.endswith('.py')
        _add_target_paths(
            files,
            seen,
            _iter_target_cli_script_paths(target_path, is_dir, is_python_file),
        )

    entries = []
    for path in sorted(files, key=lambda item: item.as_posix()):
        entry = _entry_from_script_path(root, path)
        if entry is not None:
            entries.append(entry)
    if include_cli_package:
        entries.extend(_doctor_entries(root))
    entries.sort(key=lambda item: item.command)
    return entries


def _iter_target_cli_script_paths(
    target_path: Path,
    is_dir: bool,
    is_python_file: bool,
) -> List[Path]:
    """Return targeted CLI script files for one explicit path selection."""
    if is_dir:
        return [
            path for path in target_path.rglob('*.py') if path.is_file() and is_cli_script(path)
        ]
    if not is_python_file or not target_path.exists() or not target_path.is_file():
        return []
    return [target_path] if is_cli_script(target_path) else []


def _add_target_paths(files: List[Path], seen: set, paths: List[Path]) -> None:
    """Append targeted paths while preserving stable de-duplication."""
    for path in paths:
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        files.append(resolved)


def _entry_from_script_path(root: Path, path: Path) -> Optional[CliEntry]:
    """Build one completion entry from a scripts/tools CLI file."""
    if not path.exists() or not path.is_file() or not is_cli_script(path):
        return None
    rel = path.relative_to(root).as_posix()
    module = path.relative_to(root).with_suffix('').as_posix().replace('/', '.')
    return CliEntry(command=f'python -m {module}', purpose='', source=rel)


def _doctor_entries(root: Path) -> List[CliEntry]:
    """Return package-backed doctor/init completion entries when available."""
    doctor_path = package_module_path(CLI_PACKAGE, root) / 'doctor.py'
    if not doctor_path.exists():
        return []
    return [
        CliEntry(command='di-effect doctor', purpose='', source='di_effect_cli.doctor'),
        CliEntry(command='di-effect init', purpose='', source='di_effect_cli.doctor'),
    ]


def _collect_entry_pending(
    root: Path,
    entry: CliEntry,
    prog_name: str,
    shells: List[str],
    output_root: Path,
) -> Tuple[List[Tuple[Path, str]], List[str]]:
    """Collect entry pending."""
    pending: List[Tuple[Path, str]] = []
    errors: List[str] = []
    try:
        app = _load_app(root, entry.command, entry.source)
    except (AttributeError, ImportError, OSError, TypeError, ValueError) as exc:
        errors.append(f'Failed to load {entry.command}: {exc}')
        return pending, errors

    for shell in shells:
        suffix = SHELL_SUFFIXES[shell]
        content = _render_completion(app, shell, prog_name)
        out_path = output_root / shell / f'{prog_name}.{suffix}'
        pending.append((out_path, content))
    return pending, errors


def _collect_completions(
    root: Path,
    entries,
    shells: List[str],
    output_root: Path,
    jobs: int,
) -> Tuple[List[Tuple[Path, str]], List[str]]:
    """Return collect completions."""
    pending: List[Tuple[Path, str]] = []
    errors: List[str] = []
    seen_prog_names: set = set()
    work: List[Tuple[CliEntry, str]] = []
    for entry in entries:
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
                _collect_entry_pending,
                root,
                entry,
                prog_name,
                shells,
                output_root,
            ): idx
            for idx, (entry, prog_name) in enumerate(work)
        }
        for future in as_completed(future_map):
            idx = future_map[future]
            try:
                entry_pending, entry_errors = future.result()
            except Exception as exc:
                entry = work[idx][0]
                entry_pending = []
                entry_errors = [f'Failed to load {entry.command}: {exc}']
            results.append((idx, entry_pending, entry_errors))

    for _, entry_pending, entry_errors in sorted(results, key=lambda item: item[0]):
        pending.extend(entry_pending)
        errors.extend(entry_errors)
    return pending, errors


def _check_pending(pending: List[Tuple[Path, str]]) -> int:
    """Return check pending."""
    out_of_date = []
    for path, content in pending:
        try:
            existing = read_text(path, encoding='utf-8')
        except OSError:
            existing = None
        if existing != content:
            out_of_date.append(path)
    if out_of_date:
        emit_line('Completion scripts are out of date:')
        for path in out_of_date:
            emit_line(f'- {path}')
        return 1
    emit_line('Completion scripts are up to date.')
    return 0


def _write_pending(pending: List[Tuple[Path, str]], output_root: Path) -> None:
    """Write pending."""
    for path, content in pending:
        write_text(path, content, encoding='utf-8', newline='\n', ensure_parent=True)
    emit_line(f'Wrote {len(pending)} completion script(s) to {output_root}')


def _run(args) -> int:
    """Run."""
    root = repo_root()
    _ensure_sys_path(root)
    shells, shell_code = _resolve_shells(args.shells)
    if shell_code != 0 or shells is None:
        return shell_code

    if args.paths:
        entries = _build_completion_entries_for_paths(root, args.paths)
        if not entries:
            emit_line('No CLI entries to generate completions for.')
            return 0
    else:
        entries = _build_completion_entries(root)
    output_root = Path(args.output_dir)
    jobs = _resolve_jobs(len(entries), args.jobs)
    pending, errors = _collect_completions(root, entries, shells, output_root, jobs)

    if errors:
        emit_line('Completion generation errors:')
        for message in errors:
            emit_line(f'- {message}')
        if args.check:
            return 1

    if args.check:
        return _check_pending(pending)

    _write_pending(pending, output_root)
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
