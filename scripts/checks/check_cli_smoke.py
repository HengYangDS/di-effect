"""Smoke test CLI scripts by running --help (and --version when available)."""

# ============================================================================
# Imports
# ============================================================================

import os
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._cli_inventory import build_cli_inventory
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Smoke test CLI scripts.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='CLI script files or directories to limit smoke checks.',
)


@app.command()
def run(
    ctx: typer.Context,
    verbose: bool = typer.Option(False, '--verbose', help='Print command output.'),
    jobs: Optional[int] = typer.Option(
        None,
        '--jobs',
        help='Parallel worker count (defaults to CPU-based).',
    ),
    timeout: Optional[float] = typer.Option(
        None,
        '--timeout',
        help='Timeout in seconds for each CLI call.',
    ),
    check_version: bool = typer.Option(
        True,
        '--version/--no-version',
        help='Enable or disable --version smoke checks.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    args = SimpleNamespace(
        verbose=verbose,
        jobs=jobs,
        timeout=timeout,
        check_version=check_version,
        paths=paths,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _command_to_argv(command: str) -> Optional[List[str]]:
    """Return command to argv."""
    stripped = command.strip()
    tokens = shlex.split(stripped)
    if not tokens:
        return None
    if tokens[0] == 'di-effect':
        return [sys.executable, '-m', 'di_effect_cli.doctor', *tokens[1:]]
    if tokens[0] == 'python':
        tokens[0] = sys.executable
    return tokens


def _run_command(
    argv: List[str], env: dict, root: Path, timeout: Optional[float]
) -> Tuple[int, str]:
    """Run command."""
    try:
        result = subprocess.run(
            argv,
            check=False,
            cwd=str(root),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            timeout=timeout,
        )
        output = (result.stdout or '') + (result.stderr or '')
        return result.returncode, output
    except subprocess.TimeoutExpired as exc:
        output = ((exc.stdout or '') + (exc.stderr or '')).strip()
        message = output or f'Timeout after {timeout:.1f}s'
        return 124, message


def _should_check_version(output: str) -> bool:
    """Return whether to run --version checks."""
    if '--version' not in output:
        return False
    return '--no-version' not in output


def _check_entry(
    entry,
    env: dict,
    root: Path,
    verbose: bool,
    timeout: Optional[float],
    check_version: bool,
) -> Tuple[List[Tuple[str, str, str]], List[str]]:
    """Build check entry."""
    logs: List[str] = []
    argv = _command_to_argv(entry.command)
    if not argv:
        return [(entry.command, '--help', 'invalid command')], logs
    failures: List[Tuple[str, str, str]] = []
    help_args = [*argv, '--help']
    code, output = _run_command(help_args, env, root, timeout)
    if verbose and output:
        logs.append(output.strip())
    if code != 0:
        failures.append((entry.command, '--help', output.strip()))
        return failures, logs
    if check_version and _should_check_version(output):
        code, version_output = _run_command([*argv, '--version'], env, root, timeout)
        if verbose and version_output:
            logs.append(version_output.strip())
        if code != 0:
            failures.append((entry.command, '--version', version_output.strip()))
    return failures, logs


def _resolve_jobs(entry_count: int, requested: Optional[int]) -> int:
    """Resolve worker count."""
    if entry_count <= 0:
        return 1
    if requested is None:
        env_jobs = os.environ.get('DI_EFFECT_CLI_SMOKE_JOBS')
        if env_jobs:
            try:
                requested = int(env_jobs)
            except ValueError:
                requested = None
    if requested is None:
        cpu_count = os.cpu_count() or 4
        requested = min(8, cpu_count)
    requested = max(requested, 1)
    return min(requested, entry_count)


def _resolve_timeout(value: Optional[float]) -> Optional[float]:
    if value is not None:
        return value
    raw = os.environ.get('DI_EFFECT_CLI_SMOKE_TIMEOUT')
    if not raw:
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def _resolve_check_version(value: bool) -> bool:
    raw = os.environ.get('DI_EFFECT_CLI_SMOKE_VERSION')
    if raw is None:
        return value
    return raw.strip().lower() not in {'0', 'false', 'no', 'off'}


def _normalize_targets(root: Path, paths: List[Path]) -> Tuple[List[Tuple[str, bool]], bool]:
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
        if rel.startswith('packages/di-effect-cli/'):
            include_cli_package = True
        if path.is_dir():
            prefix = rel.rstrip('/') + '/'
            targets.append((prefix, True))
        else:
            targets.append((rel, False))
    return targets, include_cli_package


def _filter_entries(entries, root: Path, paths: List[Path]) -> List:
    targets, include_cli_package = _normalize_targets(root, paths)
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


def _run_serial(entries, env: dict, root: Path, args) -> Tuple[List, List[str]]:
    failures = []
    logs: List[str] = []
    for entry in entries:
        entry_failures, entry_logs = _check_entry(
            entry,
            env,
            root,
            args.verbose,
            args.timeout,
            args.check_version,
        )
        failures.extend(entry_failures)
        logs.extend(entry_logs)
    return failures, logs


def _run_parallel(entries, env: dict, root: Path, args, jobs: int) -> Tuple[List, List[str]]:
    results: List[Tuple[int, List[Tuple[str, str, str]], List[str]]] = []
    with ThreadPoolExecutor(max_workers=jobs) as executor:
        future_map = {
            executor.submit(
                _check_entry,
                entry,
                env,
                root,
                args.verbose,
                args.timeout,
                args.check_version,
            ): idx
            for idx, entry in enumerate(entries)
        }
        for future in as_completed(future_map):
            idx = future_map[future]
            try:
                entry_failures, entry_logs = future.result()
            except Exception as exc:
                entry = entries[idx]
                entry_failures = [(entry.command, 'exception', str(exc))]
                entry_logs = []
            results.append((idx, entry_failures, entry_logs))
    failures = []
    logs: List[str] = []
    for _, entry_failures, entry_logs in sorted(results, key=lambda item: item[0]):
        failures.extend(entry_failures)
        logs.extend(entry_logs)
    return failures, logs


def _emit_logs(verbose: bool, logs: List[str]) -> None:
    if verbose and logs:
        for message in logs:
            emit_line(message)


def _emit_results(failures: List[Tuple[str, str, str]]) -> int:
    if failures:
        emit_line('CLI smoke failures:')
        for command, flag, message in failures:
            emit_line(f'- {command} {flag} failed')
            if message:
                emit_line(f'  {message}')
        return 1
    emit_line('CLI smoke checks passed.')
    return 0


def _run(args) -> int:
    """Run."""
    root = repo_root()
    env = apply_pythonpath()
    args.timeout = _resolve_timeout(args.timeout)
    args.check_version = _resolve_check_version(args.check_version)
    entries = build_cli_inventory(root)
    if args.paths:
        entries = _filter_entries(entries, root, args.paths)
    if not entries:
        emit_line('No CLI entries to check.')
        return 0
    jobs = _resolve_jobs(len(entries), args.jobs)
    if jobs == 1:
        failures, logs = _run_serial(entries, env, root, args)
    else:
        failures, logs = _run_parallel(entries, env, root, args, jobs)
    _emit_logs(args.verbose, logs)
    return _emit_results(failures)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
