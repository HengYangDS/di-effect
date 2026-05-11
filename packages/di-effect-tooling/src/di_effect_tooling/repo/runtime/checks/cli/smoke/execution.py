"""CLI smoke execution helpers.

Responsibility: Build, filter, and execute CLI smoke tasks.
Usage: Imported by the CLI smoke control module.
Boundary: No terminal rendering or cache persistence.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
import shlex
import sys
from functools import partial
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.runtime.parallel import available_cpu_count
from di_effect_tooling.cli.metadata.inventory.entry import CliEntry
from di_effect_tooling.cli.metadata.smoke_cache import cache_entry_key
from di_effect_tooling.cli.metadata.smoke_cache import cache_hit
from di_effect_tooling.cli.metadata.smoke_cache import entry_fingerprint
from di_effect_tooling.process.commands.argv import build_repo_local_di_effect_command
from di_effect_tooling.process.commands.execution.timed import run_timed_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.runtime.arguments.access import namespace_bool
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_float
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)
from di_effect_tooling.workflow.execution.support.parallel import map_ordered_tasks

# ============================================================================
# Types and Constants
# ============================================================================

Failure = Tuple[str, str, str]
Timing = dict
SMOKE_JOB_TIER_SMALL = 8
SMOKE_JOB_TIER_MEDIUM = 32
SMOKE_JOB_LIMIT_SMALL = 4
SMOKE_JOB_LIMIT_MEDIUM = 8
SMOKE_JOB_LIMIT_LARGE = 24
SMOKE_JOB_CPU_RESERVE = 1
SMOKE_JOB_LARGE_MAX_CPU_RESERVE = 4
SMOKE_JOB_LARGE_RESERVE_DIVISOR = 8
_VERSION_FLAG_RE = re.compile(r'(?<![\w-])--version(?![\w-])')
_NO_VERSION_FLAG_RE = re.compile(r'(?<![\w-])--no-version(?![\w-])')
_VERSION_VALUE_OPTION_RE = re.compile(
    r'(?<![\w-])--version(?![\w-])\s+'
    r'(?:TEXT|INTEGER|FLOAT|PATH|FILE|DIRECTORY|UUID|DATE|DATETIME|CHOICE)\b'
)

# ============================================================================
# Public API
# ============================================================================


def resolve_jobs(entry_count: int, requested: Optional[int]) -> int:
    """Resolve worker count for smoke checks."""
    if entry_count <= 0:
        return 1
    requested = requested if requested is not None else _env_int('DI_EFFECT_CLI_SMOKE_JOBS')
    if requested is None:
        requested = _default_jobs(entry_count)
    return min(max(requested, 1), entry_count)


def resolve_timeout(value: Optional[float]) -> Optional[float]:
    """Resolve timeout from CLI or environment."""
    if value is not None:
        return value
    raw = os.environ.get('DI_EFFECT_CLI_SMOKE_TIMEOUT')
    if not raw:
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def resolve_check_version(value: bool) -> bool:
    """Resolve whether to run ``--version`` checks."""
    raw = os.environ.get('DI_EFFECT_CLI_SMOKE_VERSION')
    if raw is None:
        return value
    return raw.strip().lower() not in {'0', 'false', 'no', 'off'}


def should_check_version(output: str) -> bool:
    """Return whether help output advertises a standalone ``--version`` flag."""
    if _VERSION_FLAG_RE.search(output) is None:
        return False
    if _NO_VERSION_FLAG_RE.search(output) is not None:
        return False
    return _VERSION_VALUE_OPTION_RE.search(output) is None


def check_entries(
    entries: List[CliEntry],
    *,
    env: dict,
    root: Path,
    args: RuntimeNamespace,
    jobs: int,
    cache_entries: Optional[dict],
    use_cache: bool,
) -> Tuple[List[Failure], List[str], List[Timing]]:
    """Run smoke checks with ordered result collation."""
    runner = partial(
        _check_entry_task,
        env=env,
        root=root,
        args=args,
        cache_entries=cache_entries,
        use_cache=use_cache,
    )
    failures, logs, timings = _collect_results(
        map_ordered_tasks(entries, runner=runner, workers=jobs)
    )
    _annotate_worker_telemetry(timings, jobs=jobs)
    return failures, logs, timings


# ============================================================================
# Private Helpers
# ============================================================================


def _check_entry_task(
    entry: CliEntry,
    env: dict,
    root: Path,
    args: RuntimeNamespace,
    cache_entries: Optional[dict],
    use_cache: bool,
) -> Tuple[List[Failure], List[str], Timing]:
    try:
        return _check_entry(
            entry,
            env=env,
            root=root,
            verbose=namespace_bool(args, 'verbose'),
            timeout=namespace_optional_float(args, 'timeout'),
            check_version=namespace_bool(args, 'check_version', True),
            cache_entries=cache_entries,
            use_cache=use_cache,
        )
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        return [(entry.command, 'exception', str(exc))], [], _timing(entry)


def _check_entry(
    entry: CliEntry,
    *,
    env: dict,
    root: Path,
    verbose: bool,
    timeout: Optional[float],
    check_version: bool,
    cache_entries: Optional[dict],
    use_cache: bool,
) -> Tuple[List[Failure], List[str], Timing]:
    logs: List[str] = []
    timing = _timing(entry)
    cache_key = cache_entry_key(entry)
    fingerprint = entry_fingerprint(entry, root)
    if use_cache and cache_hit(cache_entries, key=cache_key, fingerprint=fingerprint):
        timing.update(
            {'cached': True, 'cache_key': cache_key, 'fingerprint': fingerprint, 'ok': True}
        )
        return [], logs, timing

    argv = _command_to_argv(entry.command, root)
    if not argv:
        timing.update({'cache_key': cache_key, 'fingerprint': fingerprint, 'ok': False})
        return [(entry.command, '--help', 'invalid command')], logs, timing

    failures = _check_flag(
        entry,
        [*argv, '--help'],
        '--help',
        env=env,
        root=root,
        verbose=verbose,
        timeout=timeout,
        logs=logs,
        timing=timing,
    )
    if failures:
        timing.update({'cache_key': cache_key, 'fingerprint': fingerprint, 'ok': False})
        return failures, logs, timing

    help_output = timing.get('help_output', '')
    if check_version and should_check_version(str(help_output)):
        failures.extend(
            _check_flag(
                entry,
                [*argv, '--version'],
                '--version',
                env=env,
                root=root,
                verbose=verbose,
                timeout=timeout,
                logs=logs,
                timing=timing,
            )
        )
    timing.pop('help_output', None)
    timing.update({'cache_key': cache_key, 'fingerprint': fingerprint, 'ok': not failures})
    return failures, logs, timing


def _check_flag(
    entry: CliEntry,
    argv: List[str],
    flag: str,
    *,
    env: dict,
    root: Path,
    verbose: bool,
    timeout: Optional[float],
    logs: List[str],
    timing: Timing,
) -> List[Failure]:
    code, output, elapsed = _run_command(argv, env, root, timeout)
    timing['calls'].append({'flag': flag, 'seconds': elapsed, 'code': code})
    if flag == '--help':
        timing['help_output'] = output
    if verbose and output:
        logs.append(output.strip())
    if code == 0:
        return []
    return [(entry.command, flag, output.strip())]


def _run_command(
    argv: List[str], env: dict, root: Path, timeout: Optional[float]
) -> Tuple[int, str, float]:
    result = run_timed_command(argv, cwd=root, env=env, timeout=timeout)
    output = (result.stdout + result.stderr).strip()
    if result.timed_out:
        message = output or (f'Timeout after {timeout:.1f}s' if timeout else 'Timeout')
        return command_exit_code(result), message, result.elapsed
    return command_exit_code(result), output, result.elapsed


def _command_to_argv(command: str, root: Path) -> Optional[List[str]]:
    tokens = shlex.split(command.strip())
    if not tokens:
        return None
    if tokens[0] == COMMAND_PLANE_PUBLIC_ENTRYPOINT:
        return build_repo_local_di_effect_command(root, *tokens[1:])
    if tokens[0] == 'python':
        tokens[0] = sys.executable
    return tokens


def _collect_results(
    results: List[Tuple[List[Failure], List[str], Timing]],
) -> Tuple[List[Failure], List[str], List[Timing]]:
    failures: List[Failure] = []
    logs: List[str] = []
    timings: List[Timing] = []
    for entry_failures, entry_logs, entry_timing in results:
        failures.extend(entry_failures)
        logs.extend(entry_logs)
        timings.append(entry_timing)
    return failures, logs, timings


def _annotate_worker_telemetry(timings: List[Timing], *, jobs: int) -> None:
    worker_count = max(1, int(jobs or 1))
    for timing in timings:
        timing['workers'] = worker_count


def _timing(entry: CliEntry) -> Timing:
    return {'command': entry.command, 'source': entry.source, 'calls': []}


def _env_int(name: str) -> Optional[int]:
    raw = os.environ.get(name)
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _default_jobs(entry_count: int) -> int:
    cpu_count = available_cpu_count(fallback=SMOKE_JOB_LIMIT_SMALL + SMOKE_JOB_CPU_RESERVE)
    available_workers = max(1, cpu_count - SMOKE_JOB_CPU_RESERVE)
    if entry_count < SMOKE_JOB_TIER_SMALL:
        return min(SMOKE_JOB_LIMIT_SMALL, available_workers)
    if entry_count < SMOKE_JOB_TIER_MEDIUM:
        return min(SMOKE_JOB_LIMIT_MEDIUM, available_workers)
    large_scope_reserve = max(
        SMOKE_JOB_CPU_RESERVE,
        min(SMOKE_JOB_LARGE_MAX_CPU_RESERVE, cpu_count // SMOKE_JOB_LARGE_RESERVE_DIVISOR),
    )
    large_scope_workers = min(
        SMOKE_JOB_LIMIT_LARGE,
        max(1, cpu_count - large_scope_reserve),
    )
    return min(entry_count, large_scope_workers)
