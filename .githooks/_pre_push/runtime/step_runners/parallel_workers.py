"""Private pre-push parallel worker helpers."""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from typing import TYPE_CHECKING
from typing import Protocol

from attrs import frozen

from _pre_push.runtime.step_runners.parallel_capture import _docker_shadow_process_env
from _pre_push.runtime.step_runners.parallel_capture import _emit_captured_output
from _pre_push.runtime.step_runners.parallel_shadow import _cleanup_parallel_shadow_root

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence
    from pathlib import Path

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ParallelWorkerResult:
    """Captured result for one deterministic parallel worker slot."""

    worker_index: int
    label: str
    elapsed: float
    code: int
    stdout: str
    stderr: str


class _ParallelWorkerRuntime(Protocol):
    """Runtime capabilities required by parallel worker execution."""

    run_capture: Callable[..., tuple[int, str, str]]
    build_docker_shadow_capture_command: Callable[..., Sequence[str]]
    cleanup_docker_shadow: Callable[..., int]
    service: str
    worker_cap: int


def _run_parallel_worker(
    *,
    index: int,
    label: str,
    command: Sequence[str],
    context: dict,
) -> _ParallelWorkerResult:
    """Run one parallel worker command and capture deterministic output."""
    root = context['root']
    host_mode = bool(context['host_mode'])
    shared_env = context['shared_env']
    run_capture = context['run_capture']
    build_docker_shadow_capture_command = context['build_docker_shadow_capture_command']
    service = context['service']
    shared_shadow_root = context['shared_shadow_root']
    started = time.monotonic()
    if host_mode:
        code, stdout, stderr = run_capture(command, cwd=root, env=shared_env)
    else:
        code, stdout, stderr = run_capture(
            build_docker_shadow_capture_command(
                command=command,
                service=service,
                env=shared_env,
                sync_back='none',
                shadow_root=shared_shadow_root,
                reuse_shadow_root=bool(shared_shadow_root),
            ),
            cwd=root,
            env=_docker_shadow_process_env(root, shared_env),
        )
    elapsed = time.monotonic() - started
    return _ParallelWorkerResult(index, label, elapsed, code, stdout, stderr)


def _collect_parallel_worker_results(
    *,
    steps: Sequence[tuple[str, Sequence[str]]],
    workers: int,
    worker_context: dict,
) -> list[_ParallelWorkerResult]:
    """Run parallel workers and return captured results in completion order."""
    results: list[_ParallelWorkerResult] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        future_map = {
            pool.submit(
                _run_parallel_worker,
                index=index,
                label=label,
                command=command,
                context=worker_context,
            ): index
            for index, (label, command) in enumerate(steps)
        }
        results.extend(future.result() for future in as_completed(future_map))
    return results


def _emit_parallel_worker_results(results: Sequence[_ParallelWorkerResult]) -> int:
    """Emit captured parallel output in step order and return the first failure."""
    failure_code = 0
    for result in sorted(results, key=lambda item: item.worker_index):
        sys.stdout.write(f'[pre-push] {result.label} finished in {result.elapsed:.2f}s\n')
        _emit_captured_output(result.stdout, result.stderr)
        if result.code != 0 and failure_code == 0:
            failure_code = result.code
            sys.stdout.write(f'[pre-push] failed at {result.label} (exit={result.code})\n')
    return int(failure_code)


def _parallel_worker_context(
    *,
    root: Path,
    host_mode: bool,
    runtime: _ParallelWorkerRuntime,
    shared_env: dict | None,
    shared_shadow_root: str | None,
) -> dict:
    """Return worker execution context for one parallel stage batch."""
    return {
        'root': root,
        'host_mode': host_mode,
        'shared_env': shared_env,
        'run_capture': runtime.run_capture,
        'build_docker_shadow_capture_command': runtime.build_docker_shadow_capture_command,
        'service': runtime.service,
        'shared_shadow_root': shared_shadow_root,
    }


def _parallel_worker_count(
    runtime: _ParallelWorkerRuntime, steps: Sequence[tuple[str, Sequence[str]]]
) -> int:
    """Return the bounded worker count for one parallel step batch."""
    return min(int(runtime.worker_cap), len(steps))


def _run_parallel_batch(
    root: Path,
    *,
    host_mode: bool,
    steps: Sequence[tuple[str, Sequence[str]]],
    workers: int,
    runtime: _ParallelWorkerRuntime,
    shared_env: dict | None,
    shared_shadow_root: str | None,
) -> list[_ParallelWorkerResult]:
    """Run one prepared parallel worker batch and always clean up its shadow root."""
    try:
        return _collect_parallel_worker_results(
            steps=steps,
            workers=workers,
            worker_context=_parallel_worker_context(
                root=root,
                host_mode=host_mode,
                runtime=runtime,
                shared_env=shared_env,
                shared_shadow_root=shared_shadow_root,
            ),
        )
    finally:
        _cleanup_parallel_shadow_root(
            root,
            runtime=runtime,
            shared_shadow_root=shared_shadow_root,
        )
