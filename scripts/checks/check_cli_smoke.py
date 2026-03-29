"""Smoke test CLI scripts by running --help (and --version when available)."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import os
import re
import shlex
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.inventory import CliEntry
from di_effect_tooling.cli.inventory import iter_cli_scripts
from di_effect_tooling.cli.output import emit_passthrough
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_timed_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.layout import CLI_PACKAGE
from di_effect_tooling.repo.packages import package_module_path
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
SMOKE_JOB_TIER_SMALL = 8
SMOKE_JOB_TIER_MEDIUM = 32
SMOKE_JOB_LIMIT_SMALL = 4
SMOKE_JOB_LIMIT_MEDIUM = 8
SMOKE_JOB_LIMIT_LARGE = 12
CACHE_ENV = 'DI_EFFECT_CLI_SMOKE_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_CLI_SMOKE_CACHE_PATH'
CACHE_VERSION = 2
DEFAULT_CACHE_PATH = Path('var/cache/cli_smoke.json')
ENV_FINGERPRINT_SOURCES = (
    '.config/requirements/requirements-dev.lock',
    '.config/requirements/requirements-dev.txt',
    'pyproject.toml',
)
_ENV_FINGERPRINT: Optional[str] = None
_VERSION_FLAG_RE = re.compile(r'(?<![\w-])--version(?![\w-])')
_NO_VERSION_FLAG_RE = re.compile(r'(?<![\w-])--no-version(?![\w-])')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Smoke test CLI scripts.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='CLI script files or directories to limit smoke checks.',
)


@app.command()
def run(  # noqa: PLR0913 - CLI surface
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
    cache: Optional[bool] = typer.Option(
        None,
        '--cache/--no-cache',
        help='Use cached CLI smoke results when available.',
    ),
    cache_path: Optional[str] = typer.Option(
        None,
        '--cache-path',
        help='Cache file path override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run CLI smoke checks.

    Args:
        ctx (typer.Context): Typer context.
        verbose (bool): Whether to print command output.
        jobs (Optional[int]): Parallel worker count override.
        timeout (Optional[float]): Timeout in seconds per CLI call.
        check_version (bool): Whether to run --version checks.
        cache (Optional[bool]): Whether to use cached smoke results.
        cache_path (Optional[str]): Cache file path override.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.
        paths (List[Path]): Optional CLI script paths to limit checks.

    Returns:
        int: Exit code.
    """
    args = SimpleNamespace(
        verbose=verbose,
        jobs=jobs,
        timeout=timeout,
        check_version=check_version,
        cache=cache,
        cache_path=cache_path,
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
    """Convert a command string into argv.

    Args:
        command (str): Command string.

    Returns:
        Optional[List[str]]: argv tokens or None when empty.

    Notes:
        Internal helper.
    """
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
) -> Tuple[int, str, float]:
    """Run a command and capture output and elapsed time.

    Args:
        argv (List[str]): argv tokens.
        env (dict): Environment overrides.
        root (Path): Working directory.
        timeout (Optional[float]): Timeout in seconds.

    Returns:
        Tuple[int, str, float]: Exit code, output, and elapsed seconds.

    Notes:
        Internal helper.
    """
    result = run_timed_command(argv, cwd=root, env=env, timeout=timeout)
    output = (result.stdout + result.stderr).strip()
    if result.timed_out:
        message = output or f'Timeout after {timeout:.1f}s' if timeout else 'Timeout'
        return result.returncode, message, result.elapsed
    return result.returncode, output, result.elapsed


def _should_check_version(output: str) -> bool:
    """Return whether --version should be executed.

    Args:
        output (str): Help output to inspect.

    Returns:
        bool: True when --version should be checked.

    Notes:
        Internal helper.
    """
    if _VERSION_FLAG_RE.search(output) is None:
        return False
    return _NO_VERSION_FLAG_RE.search(output) is None


def _check_entry(
    entry: CliEntry,
    env: dict,
    root: Path,
    verbose: bool,
    timeout: Optional[float],
    check_version: bool,
    cache_entries: Optional[dict],
    use_cache: bool,
) -> Tuple[List[Tuple[str, str, str]], List[str], dict]:
    """Run smoke checks for a CLI entry.

    Args:
        entry (CliEntry): CLI entry to check.
        env (dict): Environment overrides.
        root (Path): Repo root.
        verbose (bool): Whether to capture verbose output.
        timeout (Optional[float]): Timeout in seconds.
        check_version (bool): Whether to run --version checks.
        cache_entries (Optional[dict]): Cache entries mapping.
        use_cache (bool): Whether to use cache.

    Returns:
        Tuple[List[Tuple[str, str, str]], List[str], dict]: Failures, logs, and timing data.

    Notes:
        Internal helper.
    """
    logs: List[str] = []
    timing = {'command': entry.command, 'source': entry.source, 'calls': []}
    cache_key = _cache_key(entry)
    fingerprint = _entry_fingerprint(entry, root)
    if use_cache and cache_entries is not None and fingerprint:
        cached = cache_entries.get(cache_key, {})
        if cached.get('fingerprint') == fingerprint:
            timing.update(
                {
                    'cached': True,
                    'cache_key': cache_key,
                    'fingerprint': fingerprint,
                    'ok': True,
                }
            )
            return [], logs, timing
    argv = _command_to_argv(entry.command)
    if not argv:
        timing.update({'cache_key': cache_key, 'fingerprint': fingerprint, 'ok': False})
        return [(entry.command, '--help', 'invalid command')], logs, timing
    failures: List[Tuple[str, str, str]] = []
    help_args = [*argv, '--help']
    code, output, elapsed = _run_command(help_args, env, root, timeout)
    timing['calls'].append({'flag': '--help', 'seconds': elapsed, 'code': code})
    if verbose and output:
        logs.append(output.strip())
    if code != 0:
        failures.append((entry.command, '--help', output.strip()))
        timing.update({'cache_key': cache_key, 'fingerprint': fingerprint, 'ok': False})
        return failures, logs, timing
    if check_version and _should_check_version(output):
        code, version_output, elapsed = _run_command([*argv, '--version'], env, root, timeout)
        timing['calls'].append({'flag': '--version', 'seconds': elapsed, 'code': code})
        if verbose and version_output:
            logs.append(version_output.strip())
        if code != 0:
            failures.append((entry.command, '--version', version_output.strip()))
    timing.update({'cache_key': cache_key, 'fingerprint': fingerprint, 'ok': not failures})
    return failures, logs, timing


def _resolve_jobs(entry_count: int, requested: Optional[int]) -> int:
    """Resolve worker count for smoke checks.

    Args:
        entry_count (int): Number of CLI entries.
        requested (Optional[int]): Requested worker count.

    Returns:
        int: Worker count.

    Notes:
        Internal helper.
    """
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
        cpu_count = os.cpu_count() or SMOKE_JOB_LIMIT_SMALL
        if entry_count < SMOKE_JOB_TIER_SMALL:
            requested = min(SMOKE_JOB_LIMIT_SMALL, cpu_count)
        elif entry_count < SMOKE_JOB_TIER_MEDIUM:
            requested = min(SMOKE_JOB_LIMIT_MEDIUM, cpu_count)
        else:
            requested = min(SMOKE_JOB_LIMIT_LARGE, cpu_count)
    requested = max(requested, 1)
    return min(requested, entry_count)


def _resolve_timeout(value: Optional[float]) -> Optional[float]:
    """Resolve timeout from CLI or environment.

    Args:
        value (Optional[float]): CLI timeout override.

    Returns:
        Optional[float]: Timeout value in seconds.

    Notes:
        Internal helper.
    """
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
    """Resolve whether to run --version checks.

    Args:
        value (bool): CLI flag value.

    Returns:
        bool: Resolved check flag.

    Notes:
        Internal helper.
    """
    raw = os.environ.get('DI_EFFECT_CLI_SMOKE_VERSION')
    if raw is None:
        return value
    return raw.strip().lower() not in {'0', 'false', 'no', 'off'}


def _resolve_cache_enabled(value: Optional[bool]) -> bool:
    """Resolve whether cache is enabled.

    Args:
        value (Optional[bool]): CLI cache flag override.

    Returns:
        bool: True when cache is enabled.

    Notes:
        Internal helper.
    """
    return resolve_cache_enabled(value=value, env_name=CACHE_ENV, default=False)


def _resolve_cache_path(root: Path, value: Optional[str]) -> Path:
    """Resolve the cache path.

    Args:
        root (Path): Repo root.
        value (Optional[str]): Cache path override.

    Returns:
        Path: Cache file path.

    Notes:
        Internal helper.
    """
    return resolve_cache_path(
        root=root,
        value=value,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def _load_cache(path: Path) -> dict:
    """Load cache entries from disk.

    Args:
        path (Path): Cache file path.

    Returns:
        dict: Cache entries mapping.

    Notes:
        Internal helper.
    """
    return load_cache_entries(path)


def _save_cache(path: Path, entries: dict) -> None:
    """Persist cache entries to disk.

    Args:
        path (Path): Cache file path.
        entries (dict): Cache entries mapping.

    Notes:
        Internal helper.
    """
    save_cache_entries(path=path, entries=entries, version=CACHE_VERSION)


def _cache_key(entry: CliEntry) -> str:
    """Return the cache key for a CLI entry.

    Args:
        entry (CliEntry): CLI entry instance.

    Returns:
        str: Cache key string.

    Notes:
        Internal helper.
    """
    return entry.command


def _resolve_env_fingerprint(root: Path) -> str:
    """Compute a fingerprint for the runtime environment.

    Args:
        root (Path): Repo root.

    Returns:
        str: Environment fingerprint.

    Notes:
        Internal helper.
    """
    global _ENV_FINGERPRINT  # noqa: PLW0603
    if _ENV_FINGERPRINT is not None:
        return _ENV_FINGERPRINT
    tokens = [sys.version, sys.executable]
    for rel in ENV_FINGERPRINT_SOURCES:
        path = (root / rel).resolve()
        if not path.exists():
            continue
        try:
            stat = path.stat()
        except OSError:
            continue
        tokens.append('{0}:{1}:{2}'.format(rel, stat.st_mtime_ns, stat.st_size))
    digest = hashlib.sha256('|'.join(tokens).encode('utf-8')).hexdigest()
    _ENV_FINGERPRINT = digest
    return digest


def _entry_fingerprint(entry: CliEntry, root: Path) -> Optional[str]:
    """Compute a fingerprint for a CLI entry source.

    Args:
        entry (CliEntry): CLI entry instance.
        root (Path): Repo root.

    Returns:
        Optional[str]: Fingerprint token or None when unavailable.

    Notes:
        Internal helper.
    """
    source_path = _resolve_entry_source_path(entry, root)
    if source_path is None or not source_path.exists() or not source_path.is_file():
        return None
    try:
        stat = source_path.stat()
    except OSError:
        return None
    env_fingerprint = _resolve_env_fingerprint(root)
    token = '{0}:{1}:{2}:{3}'.format(
        source_path.as_posix(), stat.st_mtime_ns, stat.st_size, env_fingerprint
    )
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def _resolve_entry_source_path(entry: CliEntry, root: Path) -> Optional[Path]:
    """Resolve the source path for a CLI entry.

    Args:
        entry (CliEntry): CLI entry instance.
        root (Path): Repo root.

    Returns:
        Optional[Path]: Source path or None when unavailable.

    Notes:
        Internal helper.
    """
    if entry.source == 'di_effect_cli.doctor':
        return package_module_path(CLI_PACKAGE, root) / 'doctor.py'
    if not entry.source.endswith('.py'):
        return None
    return (root / entry.source).resolve()


def _normalize_targets(root: Path, paths: List[Path]) -> Tuple[List[Tuple[str, bool]], bool]:
    """Normalize CLI path filters into match targets.

    Args:
        root (Path): Repo root.
        paths (List[Path]): Raw CLI path filters.

    Returns:
        Tuple[List[Tuple[str, bool]], bool]: Targets and CLI package inclusion flag.

    Notes:
        Internal helper.
    """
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


def _filter_entries(entries: List[CliEntry], root: Path, paths: List[Path]) -> List[CliEntry]:
    """Filter CLI entries by path targets.

    Args:
        entries (List[CliEntry]): CLI entries list.
        root (Path): Repo root.
        paths (List[Path]): Path filters.

    Returns:
        List[CliEntry]: Filtered CLI entries.

    Notes:
        Internal helper.
    """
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


def _build_smoke_entries(root: Path) -> List[CliEntry]:
    """Build CLI entries for smoke checks.

    Args:
        root (Path): Repo root.

    Returns:
        List[CliEntry]: Smoke test entries.

    Notes:
        Internal helper.
    """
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


def _run_serial(
    entries: List[CliEntry],
    env: dict,
    root: Path,
    args: SimpleNamespace,
    cache_entries: Optional[dict],
    use_cache: bool,
) -> Tuple[List[Tuple[str, str, str]], List[str], List[dict]]:
    """Run smoke checks sequentially.

    Args:
        entries (List[CliEntry]): CLI entries list.
        env (dict): Environment overrides.
        root (Path): Repo root.
        args (SimpleNamespace): Parsed CLI args.
        cache_entries (Optional[dict]): Cache entries mapping.
        use_cache (bool): Whether to use cache.

    Returns:
        Tuple[List[Tuple[str, str, str]], List[str], List[dict]]: Failures, logs, and timings.

    Notes:
        Internal helper.
    """
    failures = []
    logs: List[str] = []
    timings: List[dict] = []
    for entry in entries:
        entry_failures, entry_logs, entry_timing = _check_entry(
            entry,
            env,
            root,
            args.verbose,
            args.timeout,
            args.check_version,
            cache_entries,
            use_cache,
        )
        failures.extend(entry_failures)
        logs.extend(entry_logs)
        timings.append(entry_timing)
    return failures, logs, timings


def _run_parallel(
    entries: List[CliEntry],
    env: dict,
    root: Path,
    args: SimpleNamespace,
    jobs: int,
    cache_entries: Optional[dict],
    use_cache: bool,
) -> Tuple[List[Tuple[str, str, str]], List[str], List[dict]]:
    """Run smoke checks in parallel.

    Args:
        entries (List[CliEntry]): CLI entries list.
        env (dict): Environment overrides.
        root (Path): Repo root.
        args (SimpleNamespace): Parsed CLI args.
        jobs (int): Worker count.
        cache_entries (Optional[dict]): Cache entries mapping.
        use_cache (bool): Whether to use cache.

    Returns:
        Tuple[List[Tuple[str, str, str]], List[str], List[dict]]: Failures, logs, and timings.

    Notes:
        Internal helper.
    """
    results: List[Tuple[int, List[Tuple[str, str, str]], List[str], dict]] = []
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
                cache_entries,
                use_cache,
            ): idx
            for idx, entry in enumerate(entries)
        }
        for future in as_completed(future_map):
            idx = future_map[future]
            try:
                entry_failures, entry_logs, entry_timing = future.result()
            except Exception as exc:
                entry = entries[idx]
                entry_failures = [(entry.command, 'exception', str(exc))]
                entry_logs = []
                entry_timing = {'command': entry.command, 'source': entry.source, 'calls': []}
            results.append((idx, entry_failures, entry_logs, entry_timing))
    failures = []
    logs: List[str] = []
    timings: List[dict] = []
    for _, entry_failures, entry_logs, entry_timing in sorted(results, key=lambda item: item[0]):
        failures.extend(entry_failures)
        logs.extend(entry_logs)
        timings.append(entry_timing)
    return failures, logs, timings


def _emit_logs(verbose: bool, logs: List[str]) -> None:
    """Emit verbose logs when enabled.

    Args:
        verbose (bool): Whether to emit logs.
        logs (List[str]): Log messages.

    Notes:
        Internal helper.
    """
    if verbose and logs:
        for message in logs:
            emit_passthrough(message)


def _timing_stats(timings: List[dict]) -> Tuple[int, float, float, int]:
    """Return aggregate timing statistics."""
    entry_count = len(timings)
    total_elapsed = sum(
        sum(call['seconds'] for call in entry.get('calls', ())) for entry in timings
    )
    avg_elapsed = total_elapsed / entry_count if entry_count else 0.0
    cached_entries = sum(1 for entry in timings if entry.get('cached'))
    return entry_count, total_elapsed, avg_elapsed, cached_entries


def _render_failure_bullets(failures: List[Tuple[str, str, str]]) -> List[str]:
    """Render human-facing CLI smoke failure bullets."""
    bullets = []
    for command, flag, message in failures:
        lines = ['{0} {1}'.format(command, flag)]
        if message:
            lines.append('  - {0}'.format(message))
        bullets.append('\n'.join(lines))
    return bullets


def _render_timing_bullets(timings: List[dict], *, top_n: int = 10) -> List[str]:
    """Render timing bullets ordered by slowest command."""
    ranked: List[Tuple[float, dict]] = []
    for entry in timings:
        elapsed = sum(call['seconds'] for call in entry.get('calls', ()))
        ranked.append((elapsed, entry))
    ranked.sort(key=lambda item: item[0], reverse=True)

    bullets = []
    for elapsed, entry in ranked[:top_n]:
        if entry.get('cached'):
            detail = 'cached'
        elif entry.get('calls'):
            detail = ', '.join(
                '{0}={1:.2f}s'.format(call['flag'], call['seconds'])
                for call in entry.get('calls', ())
            )
        else:
            detail = 'no timing data'
        bullets.append('{0} ({1}, total={2:.2f}s)'.format(entry['command'], detail, elapsed))
    return bullets


def _render_failure_report(
    failures: List[Tuple[str, str, str]],
    timings: List[dict],
) -> str:
    """Render one structured CLI smoke failure report."""
    entry_count, total_elapsed, avg_elapsed, cached_entries = _timing_stats(timings)
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('CLI entries', entry_count),
                ('Failures', len(failures)),
                ('Cached entries', cached_entries),
                ('Total elapsed', '{0:.2f}s'.format(total_elapsed)),
                ('Average elapsed', '{0:.2f}s'.format(avg_elapsed)),
            ],
        ),
        render_section(
            'Failed commands',
            bullets=_render_failure_bullets(failures),
        ),
    ]
    timing_bullets = _render_timing_bullets(timings)
    if timing_bullets:
        sections.append(render_section('Slowest commands', bullets=timing_bullets))
    sections.append(
        render_section(
            'Hint',
            bullets=['rerun with --verbose to inspect stdout/stderr for failing commands'],
        )
    )
    return render_report('CLI smoke', sections)


def _emit_results(failures: List[Tuple[str, str, str]], timings: List[dict]) -> int:
    """Emit failure summary and return status.

    Args:
        failures (List[Tuple[str, str, str]]): Failure tuples.
        timings (List[dict]): Timing payloads.

    Returns:
        int: Exit code.

    Notes:
        Internal helper.
    """
    if failures:
        emit_report(_render_failure_report(failures, timings), level='error')
        return 1
    entry_count, total_elapsed, avg_elapsed, cached_entries = _timing_stats(timings)
    detail = 'checked {0} CLI entry point(s) in {1:.2f}s ({2:.2f}s avg'.format(
        entry_count,
        total_elapsed,
        avg_elapsed,
    )
    if cached_entries:
        detail += ', {0} cached'.format(cached_entries)
    detail += ')'
    emit_check_success('CLI smoke', detail=detail)
    return 0


def _update_cache(
    cache_path: Optional[Path],
    cache_entries: Optional[dict],
    timings: List[dict],
) -> None:
    """Update the smoke cache with successful timings.

    Args:
        cache_path (Optional[Path]): Cache file path.
        cache_entries (Optional[dict]): Cache entries mapping.
        timings (List[dict]): Timing payloads.

    Notes:
        Internal helper.
    """
    if cache_path is None or cache_entries is None:
        return
    now = int(time.time())
    updated = False
    for entry in timings:
        if entry.get('cached'):
            continue
        if not entry.get('ok'):
            continue
        cache_key = entry.get('cache_key')
        fingerprint = entry.get('fingerprint')
        if not cache_key or not fingerprint:
            continue
        cache_entries[cache_key] = {'fingerprint': fingerprint, 'timestamp': now}
        updated = True
    if updated:
        _save_cache(cache_path, cache_entries)


def _run(args: SimpleNamespace) -> int:
    """Run the CLI smoke workflow.

    Args:
        args (SimpleNamespace): Parsed CLI args.

    Returns:
        int: Exit code.

    Notes:
        Internal helper.
    """
    root = repo_root()
    env = apply_pythonpath()
    args.timeout = _resolve_timeout(args.timeout)
    args.check_version = _resolve_check_version(args.check_version)
    cache_enabled = _resolve_cache_enabled(args.cache)
    cache_path = _resolve_cache_path(root, args.cache_path) if cache_enabled else None
    cache_entries = _load_cache(cache_path) if cache_enabled and cache_path else None
    entries = _build_smoke_entries(root)
    if args.paths:
        entries = _filter_entries(entries, root, args.paths)
    if not entries:
        emit_check_skip('CLI smoke', reason='no CLI entries to check')
        return 0
    jobs = _resolve_jobs(len(entries), args.jobs)
    if jobs == 1:
        failures, logs, timings = _run_serial(
            entries, env, root, args, cache_entries, cache_enabled
        )
    else:
        failures, logs, timings = _run_parallel(
            entries, env, root, args, jobs, cache_entries, cache_enabled
        )
    _emit_logs(args.verbose, logs)
    exit_code = _emit_results(failures, timings)
    if cache_enabled:
        _update_cache(cache_path, cache_entries, timings)
    return exit_code


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI smoke checker.

    Returns:
        int: Exit code.
    """
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
