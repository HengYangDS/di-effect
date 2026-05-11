"""Parallel pre-push execution helpers."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Callable
from typing import Optional
from typing import Sequence
from typing import Tuple

from _pre_push.runtime.step_runners.parallel_capture import _parallel_capture_context
from _pre_push.runtime.step_runners.parallel_capture import _serial_capture_runtime
from _pre_push.runtime.step_runners.parallel_shadow import _prepare_parallel_shadow_root
from _pre_push.runtime.step_runners.parallel_workers import _emit_parallel_worker_results
from _pre_push.runtime.step_runners.parallel_workers import _parallel_worker_count
from _pre_push.runtime.step_runners.parallel_workers import _run_parallel_batch

# ============================================================================
# Private Helpers
# ============================================================================


def _run_parallel_steps_serially(
    root: Path,
    *,
    host_mode: bool,
    steps: Sequence[Tuple[str, Sequence[str]]],
    runtime: object,
    run_named_step: Callable[..., int],
    shared_env: Optional[dict],
    capture_context: dict,
) -> int:
    """Run the parallel-capable steps serially when worker capacity is one."""
    serial_runtime = _serial_capture_runtime(
        runtime,
        capture_context=capture_context,
    )
    for label, command in steps:
        code = run_named_step(
            root,
            host_mode=host_mode,
            label=label,
            command=command,
            runtime=serial_runtime,
            shared_env=shared_env,
        )
        if code != 0:
            return int(code)
    return 0


def _emit_parallel_batch_start(
    *,
    steps: Sequence[Tuple[str, Sequence[str]]],
    workers: int,
) -> None:
    """Emit the batch header for one parallel template run."""
    sys.stdout.write(
        f'[pre-push] running {len(steps)} template stage(s) in parallel (workers={workers})...\n'
    )


def _run_parallel_named_steps(
    root: Path,
    *,
    host_mode: bool,
    steps: Sequence[Tuple[str, Sequence[str]]],
    runtime: object,
    run_named_step: Callable[..., int],
    shared_env: Optional[dict] = None,
    shared_shadow: bool,
) -> int:
    """Run named steps in parallel and emit deterministic output."""
    if not steps:
        return 0
    workers = _parallel_worker_count(runtime, steps)
    capture_context = _parallel_capture_context(runtime)
    if workers <= 1:
        return _run_parallel_steps_serially(
            root,
            host_mode=host_mode,
            steps=steps,
            runtime=runtime,
            run_named_step=run_named_step,
            shared_env=shared_env,
            capture_context=capture_context,
        )
    _emit_parallel_batch_start(steps=steps, workers=workers)
    shared_shadow_root, prepare_code = _prepare_parallel_shadow_root(
        root,
        host_mode=host_mode,
        runtime=runtime,
        shared_env=shared_env,
        shared_shadow=shared_shadow,
    )
    if prepare_code != 0:
        return int(prepare_code)
    results = _run_parallel_batch(
        root,
        host_mode=host_mode,
        steps=steps,
        workers=workers,
        runtime=runtime,
        shared_env=shared_env,
        shared_shadow_root=shared_shadow_root,
    )
    return _emit_parallel_worker_results(results)
