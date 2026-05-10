"""CLI smoke execution helpers.

Responsibility: Build, filter, and execute CLI smoke tasks.
Usage: Imported by the CLI smoke control module.
Boundary: No terminal rendering or cache persistence.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import shlex
import sys
import tempfile
from functools import partial
from json import JSONDecodeError
from math import ceil
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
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
from di_effect_tooling.repo.runtime.checks.cli.smoke.version import should_check_version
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
SMOKE_BATCH_MIN_ENTRIES = 2
SMOKE_BATCH_DISABLED_VALUES = frozenset({'0', 'false', 'no', 'off'})
SMOKE_BATCH_ENV = 'DI_EFFECT_CLI_SMOKE_BATCH'
SMOKE_BATCH_WORKER_MODULE = 'di_effect_cli.doctor.runtime._smoke.batch_worker'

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
    timeout = namespace_optional_float(args, 'timeout')
    if _can_use_batch(entries, timeout=timeout):
        failures, logs, timings = _check_entries_batched(
            entries,
            env=env,
            root=root,
            args=args,
            jobs=jobs,
            cache_entries=cache_entries,
            use_cache=use_cache,
        )
        _annotate_worker_telemetry(timings, jobs=jobs)
        return failures, logs, timings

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


def _can_use_batch(entries: Sequence[CliEntry], *, timeout: Optional[float]) -> bool:
    """Return whether this run can use process-batched command-plane probing."""
    if timeout is not None:
        return False
    if len(entries) < SMOKE_BATCH_MIN_ENTRIES:
        return False
    return os.environ.get(SMOKE_BATCH_ENV, '').strip().lower() not in SMOKE_BATCH_DISABLED_VALUES


def _check_entries_batched(
    entries: List[CliEntry],
    *,
    env: dict,
    root: Path,
    args: RuntimeNamespace,
    jobs: int,
    cache_entries: Optional[dict],
    use_cache: bool,
) -> Tuple[List[Failure], List[str], List[Timing]]:
    """Run cache misses through batch workers while preserving input ordering."""
    indexed_results: Dict[int, Tuple[List[Failure], List[str], Timing]] = {}
    batch_payloads: List[Tuple[int, Dict[str, object]]] = []
    fallback_entries: List[Tuple[int, CliEntry]] = []
    for index, entry in enumerate(entries):
        cached = _cached_result(entry, root=root, cache_entries=cache_entries, use_cache=use_cache)
        if cached is not None:
            indexed_results[index] = cached
            continue
        metadata = _entry_cache_metadata(entry, root)
        if _is_batchable_entry(entry):
            batch_payloads.append((index, _batch_payload(entry, metadata)))
        else:
            fallback_entries.append((index, entry))

    if batch_payloads:
        chunks = _chunk_payloads(batch_payloads, workers=jobs)
        runner = partial(
            _check_batch_task,
            env=env,
            root=root,
            verbose=namespace_bool(args, 'verbose'),
            check_version=namespace_bool(args, 'check_version', True),
        )
        for chunk_results in map_ordered_tasks(chunks, runner=runner, workers=jobs):
            indexed_results.update(chunk_results)

    if fallback_entries:
        runner = partial(
            _check_indexed_entry_task,
            env=env,
            root=root,
            args=args,
            cache_entries=cache_entries,
            use_cache=False,
        )
        indexed_results.update(map_ordered_tasks(fallback_entries, runner=runner, workers=jobs))

    return _collect_results([indexed_results[index] for index in range(len(entries))])


def _cached_result(
    entry: CliEntry,
    *,
    root: Path,
    cache_entries: Optional[dict],
    use_cache: bool,
) -> Optional[Tuple[List[Failure], List[str], Timing]]:
    """Return the cached success result for one entry, when fresh."""
    if not use_cache:
        return None
    cache_key = cache_entry_key(entry)
    fingerprint = entry_fingerprint(entry, root)
    if not cache_hit(cache_entries, key=cache_key, fingerprint=fingerprint):
        return None
    timing = _timing(entry)
    timing.update(
        {
            'cached': True,
            'cache_key': cache_key,
            'fingerprint': fingerprint,
            'ok': True,
        }
    )
    return [], [], timing


def _entry_cache_metadata(entry: CliEntry, root: Path) -> Dict[str, object]:
    """Return cache metadata shared by subprocess and batch smoke paths."""
    return {
        'cache_key': cache_entry_key(entry),
        'fingerprint': entry_fingerprint(entry, root),
    }


def _batch_payload(entry: CliEntry, metadata: Mapping[str, object]) -> Dict[str, object]:
    """Return the serializable worker payload for one CLI entry."""
    return {
        'command': entry.command,
        'source': entry.source,
        'cache_key': metadata['cache_key'],
        'fingerprint': metadata['fingerprint'],
    }


def _is_batchable_entry(entry: CliEntry) -> bool:
    tokens = _command_tokens(entry.command)
    return bool(tokens and tokens[0] == COMMAND_PLANE_PUBLIC_ENTRYPOINT)


def _command_tokens(command: str) -> Optional[List[str]]:
    try:
        tokens = shlex.split(command.strip())
    except ValueError:
        return None
    return tokens or None


def _chunk_payloads(
    payloads: Sequence[Tuple[int, Dict[str, object]]], *, workers: int
) -> List[List[Tuple[int, Dict[str, object]]]]:
    """Split worker payloads into at most ``workers`` stable ordered chunks."""
    if not payloads:
        return []
    chunk_count = min(max(1, int(workers or 1)), len(payloads))
    chunk_size = max(1, ceil(len(payloads) / chunk_count))
    return [
        list(payloads[index : index + chunk_size]) for index in range(0, len(payloads), chunk_size)
    ]


def _check_batch_task(
    payloads: Sequence[Tuple[int, Dict[str, object]]],
    *,
    env: dict,
    root: Path,
    verbose: bool,
    check_version: bool,
) -> Dict[int, Tuple[List[Failure], List[str], Timing]]:
    """Run one batch worker chunk, falling back to isolated subprocess checks on worker errors."""
    try:
        results = _run_batch_worker(
            [payload for _, payload in payloads],
            env=env,
            root=root,
            verbose=verbose,
            check_version=check_version,
        )
        return {index: result for (index, _), result in zip(payloads, results)}
    except (OSError, RuntimeError, TypeError, ValueError, JSONDecodeError):
        return {
            index: _check_entry_task(
                CliEntry(
                    command=str(payload['command']),
                    purpose='',
                    source=str(payload['source']),
                ),
                env=env,
                root=root,
                args=RuntimeNamespace(verbose=verbose, timeout=None, check_version=check_version),
                cache_entries=None,
                use_cache=False,
            )
            for index, payload in payloads
        }


def _run_batch_worker(
    payloads: Sequence[Mapping[str, object]],
    *,
    env: dict,
    root: Path,
    verbose: bool,
    check_version: bool,
) -> List[Tuple[List[Failure], List[str], Timing]]:
    """Run one external batch worker and decode ordered smoke results."""
    request = {
        'root': str(root),
        'verbose': bool(verbose),
        'check_version': bool(check_version),
        'entries': list(payloads),
    }
    with tempfile.TemporaryDirectory(prefix='di-effect-cli-smoke-') as tmp:
        tmp_path = Path(tmp)
        input_path = tmp_path / 'request.json'
        output_path = tmp_path / 'response.json'
        write_json_document(input_path, request, encoding='utf-8')
        result = run_timed_command(
            [
                sys.executable,
                '-m',
                SMOKE_BATCH_WORKER_MODULE,
                '--input',
                str(input_path),
                '--output',
                str(output_path),
            ],
            cwd=root,
            env=env,
            timeout=None,
        )
        exit_code = command_exit_code(result)
        if exit_code != 0:
            output = (result.stdout + result.stderr).strip()
            raise RuntimeError(output or f'CLI smoke batch worker failed: {exit_code}')
        if not output_path.is_file():
            raise RuntimeError('CLI smoke batch worker did not write a response.')
        response = load_json_mapping(output_path, encoding='utf-8')
    return _decode_batch_response(response, expected_count=len(payloads))


def _decode_batch_response(
    response: Mapping[str, Any], *, expected_count: int
) -> List[Tuple[List[Failure], List[str], Timing]]:
    """Decode and validate one batch worker response."""
    raw_results = response.get('results')
    if not isinstance(raw_results, list) or len(raw_results) != expected_count:
        raise RuntimeError('CLI smoke batch worker returned an invalid result count.')
    return [_decode_batch_result(item) for item in raw_results]


def _decode_batch_result(item: object) -> Tuple[List[Failure], List[str], Timing]:
    if not isinstance(item, dict):
        raise TypeError('CLI smoke batch worker returned a non-mapping result.')
    item_mapping = cast(Mapping[str, object], item)
    failures = [
        (str(command), str(flag), str(output))
        for command, flag, output in _as_list(item_mapping.get('failures'))
    ]
    logs = [str(value) for value in _as_list(item_mapping.get('logs'))]
    timing = item_mapping.get('timing')
    if not isinstance(timing, dict):
        raise TypeError('CLI smoke batch worker returned a result without timing.')
    return failures, logs, timing


def _as_list(value: object) -> List[Any]:
    if isinstance(value, list):
        return value
    return []


def _check_indexed_entry_task(
    item: Tuple[int, CliEntry],
    env: dict,
    root: Path,
    args: RuntimeNamespace,
    cache_entries: Optional[dict],
    use_cache: bool,
) -> Tuple[int, Tuple[List[Failure], List[str], Timing]]:
    index, entry = item
    return index, _check_entry_task(
        entry,
        env=env,
        root=root,
        args=args,
        cache_entries=cache_entries,
        use_cache=use_cache,
    )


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
    """Attach run-level worker telemetry to entry timings."""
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
    cpu_count = max(1, os.cpu_count() or (SMOKE_JOB_LIMIT_SMALL + SMOKE_JOB_CPU_RESERVE))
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
