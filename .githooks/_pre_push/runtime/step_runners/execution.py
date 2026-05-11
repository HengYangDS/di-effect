"""Private pre-push execution helpers and bindings."""

# ============================================================================
# Imports
# ============================================================================

import sys
import time
from functools import partial
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import Tuple

import _pre_push.runtime.step_runners.serial as pre_push_serial
from _pre_push.runtime.step_runners.parallel import _run_parallel_named_steps
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PrePushExecutionRuntimeBindings:
    """Bound pre-push execution helpers for one runtime assembly."""

    run_named_step: Callable[..., int]
    run_parallel_named_steps: Callable[..., int]
    run_serial_named_steps: Callable[..., Tuple[int, Dict[str, float]]]


@frozen
class _PrePushExecutionRuntimeConfig:
    """Static execution dependencies for one pre-push runtime assembly."""

    run_command: Callable[..., int]
    run_capture: Callable[..., Tuple[int, str, str]]
    run_docker_shadow: Callable[..., int]
    build_docker_shadow_capture_command: Callable[..., Sequence[str]]
    prepare_docker_shadow: Callable[..., int]
    cleanup_docker_shadow: Callable[..., int]
    service: str
    worker_cap: int


@frozen
class _ExecutionRuntime:
    """Execution dependencies shared across pre-push step runners."""

    run_command: Callable[..., int]
    run_capture: Callable[..., Tuple[int, str, str]]
    run_docker_shadow: Callable[..., int]
    build_docker_shadow_capture_command: Callable[..., Sequence[str]]
    prepare_docker_shadow: Callable[..., int]
    cleanup_docker_shadow: Callable[..., int]
    service: str
    worker_cap: int


def _build_pre_push_execution_runtime_bindings(
    config: _PrePushExecutionRuntimeConfig,
) -> _PrePushExecutionRuntimeBindings:
    """Return typed pre-push execution bindings for one runtime assembly."""
    runtime = _ExecutionRuntime(
        run_command=config.run_command,
        run_capture=config.run_capture,
        run_docker_shadow=config.run_docker_shadow,
        build_docker_shadow_capture_command=config.build_docker_shadow_capture_command,
        prepare_docker_shadow=config.prepare_docker_shadow,
        cleanup_docker_shadow=config.cleanup_docker_shadow,
        service=config.service,
        worker_cap=config.worker_cap,
    )
    return _PrePushExecutionRuntimeBindings(
        run_named_step=partial(_run_named_step, runtime=runtime),
        run_parallel_named_steps=partial(
            _run_parallel_named_steps,
            runtime=runtime,
            run_named_step=_run_named_step,
        ),
        run_serial_named_steps=partial(
            pre_push_serial._run_serial_named_steps,
            runtime=runtime,
            run_named_step=_run_named_step,
        ),
    )


def _run_named_step(
    root: Path,
    *,
    host_mode: bool,
    label: str,
    command: Sequence[str],
    runtime: _ExecutionRuntime,
    shared_env: Optional[dict] = None,
    soft_fail: bool = False,
    shadow_root: Optional[str] = None,
    reuse_shadow_root: bool = False,
) -> int:
    """Run one named stage with timing output."""
    sys.stdout.write(f'[pre-push] running {label}...\n')
    started = time.monotonic()
    code = (
        runtime.run_command(list(command), cwd=root, env=shared_env if host_mode else None)
        if host_mode
        else runtime.run_docker_shadow(
            root,
            command=command,
            service=runtime.service,
            env=shared_env,
            sync_back='none',
            shadow_root=shadow_root,
            reuse_shadow_root=reuse_shadow_root,
        )
    )
    sys.stdout.write(f'[pre-push] {label} finished in {time.monotonic() - started:.2f}s\n')
    if code != 0:
        if soft_fail:
            sys.stderr.write(
                f'[pre-push] WARN: {label} failed (exit={code}); continuing because observe-only.\n'
            )
            return 0
        sys.stdout.write(f'[pre-push] failed at {label} (exit={code})\n')
    return code
