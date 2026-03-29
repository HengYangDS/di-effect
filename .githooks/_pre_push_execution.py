#!/usr/bin/env python
"""Private pre-push execution helpers.

Responsibility: centralize serial/parallel stage execution and deterministic output emission.
Usage: imported only by the sibling pre-push entrypoint.
Boundary: subprocess orchestration only; step planning stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

_SHARED_SHADOW_ROOT_PREFIX = (
    Path('/').joinpath('tmp', 'di-effect-shadow', 'repo-hook-shared').as_posix()
)

# ============================================================================
# Private Helpers
# ============================================================================


def _emit_captured_output(stdout: str, stderr: str) -> None:
    """Emit captured output in deterministic stdout-then-stderr order."""
    if stdout:
        if not stdout.endswith('\n'):
            stdout = stdout + '\n'
        sys.stdout.write(stdout)
    if stderr:
        if not stderr.endswith('\n'):
            stderr = stderr + '\n'
        sys.stderr.write(stderr)


def _shared_shadow_root() -> str:
    """Return one explicit shared shadow root path for one reusable hook batch."""
    return '{0}-{1}-{2}'.format(_SHARED_SHADOW_ROOT_PREFIX, os.getpid(), time.time_ns())


def _prepare_shared_shadow_root(
    *,
    root: Path,
    host_mode: bool,
    shared_shadow: bool,
    batch_label: str,
    shared_env: Optional[dict],
    run_command: Callable[..., int],
    docker_shadow_admin_command: Callable[..., Sequence[str]],
    python_executable: str,
    module_name: str,
    service: str,
) -> Tuple[Optional[str], int]:
    """Prepare one shared shadow root for one reusable docker batch when requested."""
    if host_mode or not shared_shadow:
        return None, 0
    shadow_root = _shared_shadow_root()
    sys.stdout.write(
        '[pre-push] preparing shared shadow root for {0}: {1}\n'.format(
            batch_label,
            shadow_root,
        )
    )
    prepare_code = run_command(
        docker_shadow_admin_command(
            action='prepare',
            python_executable=python_executable,
            module_name=module_name,
            service=service,
            shadow_root=shadow_root,
            env=shared_env,
        ),
        cwd=root,
    )
    if prepare_code != 0:
        sys.stdout.write(
            '[pre-push] failed to prepare shared shadow root (exit={0})\n'.format(prepare_code)
        )
        return None, int(prepare_code)
    return shadow_root, 0


def _cleanup_shared_shadow_root(
    *,
    root: Path,
    shadow_root: Optional[str],
    run_command: Callable[..., int],
    docker_shadow_admin_command: Callable[..., Sequence[str]],
    python_executable: str,
    module_name: str,
    service: str,
) -> None:
    """Best-effort cleanup for one shared shadow root."""
    if not shadow_root:
        return
    cleanup_code = run_command(
        docker_shadow_admin_command(
            action='cleanup',
            python_executable=python_executable,
            module_name=module_name,
            service=service,
            shadow_root=shadow_root,
            env=None,
        ),
        cwd=root,
    )
    if cleanup_code != 0:
        sys.stderr.write(
            '[pre-push] WARN: failed to clean shared shadow root {0} (exit={1}).\n'.format(
                shadow_root,
                cleanup_code,
            )
        )


def _run_parallel_worker(
    *,
    index: int,
    label: str,
    command: Sequence[str],
    context: dict,
) -> Tuple[int, str, float, int, str, str]:
    """Run one parallel worker command and capture deterministic output."""
    root = context['root']
    host_mode = bool(context['host_mode'])
    shared_env = context['shared_env']
    run_capture = context['run_capture']
    docker_shadow_command = context['docker_shadow_command']
    python_executable = context['python_executable']
    module_name = context['module_name']
    service = context['service']
    shared_shadow_root = context['shared_shadow_root']
    started = time.monotonic()
    if host_mode:
        code, stdout, stderr = run_capture(command, cwd=root, env=shared_env)
    else:
        code, stdout, stderr = run_capture(
            docker_shadow_command(
                command=command,
                python_executable=python_executable,
                module_name=module_name,
                service=service,
                env=shared_env,
                sync_back='none',
                shadow_root=shared_shadow_root,
                reuse_shadow_root=bool(shared_shadow_root),
            ),
            cwd=root,
        )
    elapsed = time.monotonic() - started
    return index, label, elapsed, code, stdout, stderr


def _run_named_step(  # noqa: PLR0913 - explicit pre-push step orchestration inputs
    root: Path,
    *,
    host_mode: bool,
    label: str,
    command: Sequence[str],
    shared_env: Optional[dict] = None,
    soft_fail: bool = False,
    shadow_root: Optional[str] = None,
    reuse_shadow_root: bool = False,
    run_command: Callable[..., int],
    docker_shadow_command: Callable[..., Sequence[str]],
    python_executable: str,
    module_name: str,
    service: str,
) -> int:
    """Run one named stage with timing output."""
    sys.stdout.write(f'[pre-push] running {label}...\n')
    started = time.monotonic()
    active_command = (
        list(command)
        if host_mode
        else docker_shadow_command(
            command=command,
            python_executable=python_executable,
            module_name=module_name,
            service=service,
            env=shared_env,
            sync_back='none',
            shadow_root=shadow_root,
            reuse_shadow_root=reuse_shadow_root,
        )
    )
    code = run_command(active_command, cwd=root, env=shared_env if host_mode else None)
    sys.stdout.write(
        '[pre-push] {0} finished in {1:.2f}s\n'.format(label, time.monotonic() - started)
    )
    if code != 0:
        if soft_fail:
            sys.stderr.write(
                '[pre-push] WARN: {0} failed (exit={1}); continuing because observe-only.\n'.format(
                    label,
                    code,
                )
            )
            return 0
        sys.stdout.write(f'[pre-push] failed at {label} (exit={code})\n')
    return code


def _uses_shared_shadow(step: dict) -> bool:
    """Return whether one serial step can safely reuse one prepared shadow root."""
    return not bool(step.get('host_mode')) and bool(step.get('shared_shadow_safe'))


def _count_shared_shadow_segment(steps: Sequence[dict], start_index: int) -> int:
    """Count consecutive serial steps that can reuse one shared shadow root."""
    count = 0
    for index in range(start_index, len(steps)):
        if not _uses_shared_shadow(steps[index]):
            break
        count += 1
    return count


def _add_stage_seconds(stage_seconds: Dict[str, float], stage_key: str, elapsed: float) -> None:
    """Accumulate one elapsed duration under one stable stage key."""
    stage_seconds[stage_key] = float(stage_seconds.get(stage_key, 0.0)) + float(elapsed)


def _prepare_serial_shadow_segment(
    *,
    root: Path,
    steps: Sequence[dict],
    index: int,
    shared_shadow_root: Optional[str],
    shared_env: Optional[dict],
    run_command: Callable[..., int],
    docker_shadow_admin_command: Callable[..., Sequence[str]],
    python_executable: str,
    module_name: str,
    service: str,
) -> Tuple[Optional[str], Optional[str], int, float]:
    """Prepare one shared shadow root for one eligible serial segment."""
    if shared_shadow_root is not None or _count_shared_shadow_segment(steps, index) <= 1:
        return shared_shadow_root, None, 0, 0.0
    stage_key = str(steps[index].get('stage_key', 'serial_steps'))
    started = time.monotonic()
    shadow_root, prepare_code = _prepare_shared_shadow_root(
        root=root,
        host_mode=False,
        shared_shadow=True,
        batch_label='serial batch',
        shared_env=shared_env,
        run_command=run_command,
        docker_shadow_admin_command=docker_shadow_admin_command,
        python_executable=python_executable,
        module_name=module_name,
        service=service,
    )
    return shadow_root, stage_key, int(prepare_code), time.monotonic() - started


def _cleanup_serial_shadow_segment(
    *,
    root: Path,
    shared_shadow_root: Optional[str],
    run_command: Callable[..., int],
    docker_shadow_admin_command: Callable[..., Sequence[str]],
    python_executable: str,
    module_name: str,
    service: str,
) -> Tuple[Optional[str], Optional[str], float]:
    """Clean one prepared serial shared shadow root and return elapsed time."""
    if shared_shadow_root is None:
        return None, None, 0.0
    started = time.monotonic()
    _cleanup_shared_shadow_root(
        root=root,
        shadow_root=shared_shadow_root,
        run_command=run_command,
        docker_shadow_admin_command=docker_shadow_admin_command,
        python_executable=python_executable,
        module_name=module_name,
        service=service,
    )
    return None, None, time.monotonic() - started


def _run_serial_named_steps(
    root: Path,
    *,
    steps: Sequence[dict],
    shared_env: Optional[dict] = None,
    run_command: Callable[..., int],
    docker_shadow_command: Callable[..., Sequence[str]],
    docker_shadow_admin_command: Callable[..., Sequence[str]],
    python_executable: str,
    module_name: str,
    service: str,
) -> Tuple[int, Dict[str, float]]:
    """Run named steps serially and reuse one shared shadow root for eligible segments."""
    stage_seconds: Dict[str, float] = {}
    if not steps:
        return 0, stage_seconds

    shared_shadow_root: Optional[str] = None
    shared_shadow_stage_key: Optional[str] = None

    try:
        for index, step in enumerate(steps):
            if _uses_shared_shadow(step):
                (
                    shared_shadow_root,
                    prepared_stage_key,
                    prepare_code,
                    prepare_elapsed,
                ) = _prepare_serial_shadow_segment(
                    root=root,
                    steps=steps,
                    index=index,
                    shared_shadow_root=shared_shadow_root,
                    shared_env=shared_env,
                    run_command=run_command,
                    docker_shadow_admin_command=docker_shadow_admin_command,
                    python_executable=python_executable,
                    module_name=module_name,
                    service=service,
                )
                if prepared_stage_key:
                    shared_shadow_stage_key = prepared_stage_key
                    _add_stage_seconds(stage_seconds, prepared_stage_key, prepare_elapsed)
                if prepare_code != 0:
                    return int(prepare_code), stage_seconds
            stage_key = str(step.get('stage_key', 'serial_steps'))
            started = time.monotonic()
            code = _run_named_step(
                root,
                host_mode=bool(step.get('host_mode')),
                label=str(step.get('label', 'unnamed step')),
                command=tuple(step.get('command', ()) or ()),
                shared_env=shared_env,
                soft_fail=bool(step.get('soft_fail', False)),
                shadow_root=shared_shadow_root if _uses_shared_shadow(step) else None,
                reuse_shadow_root=bool(shared_shadow_root and _uses_shared_shadow(step)),
                run_command=run_command,
                docker_shadow_command=docker_shadow_command,
                python_executable=python_executable,
                module_name=module_name,
                service=service,
            )
            _add_stage_seconds(stage_seconds, stage_key, time.monotonic() - started)
            next_uses_shared_shadow = index + 1 < len(steps) and _uses_shared_shadow(
                steps[index + 1]
            )
            if shared_shadow_root is not None and not next_uses_shared_shadow:
                pending_stage_key = shared_shadow_stage_key
                (
                    shared_shadow_root,
                    shared_shadow_stage_key,
                    cleanup_elapsed,
                ) = _cleanup_serial_shadow_segment(
                    root=root,
                    shared_shadow_root=shared_shadow_root,
                    run_command=run_command,
                    docker_shadow_admin_command=docker_shadow_admin_command,
                    python_executable=python_executable,
                    module_name=module_name,
                    service=service,
                )
                if pending_stage_key:
                    _add_stage_seconds(stage_seconds, pending_stage_key, cleanup_elapsed)
            if code != 0:
                return int(code), stage_seconds
    finally:
        pending_stage_key = shared_shadow_stage_key
        shared_shadow_root, shared_shadow_stage_key, cleanup_elapsed = (
            _cleanup_serial_shadow_segment(
                root=root,
                shared_shadow_root=shared_shadow_root,
                run_command=run_command,
                docker_shadow_admin_command=docker_shadow_admin_command,
                python_executable=python_executable,
                module_name=module_name,
                service=service,
            )
        )
        if pending_stage_key:
            _add_stage_seconds(stage_seconds, pending_stage_key, cleanup_elapsed)
    return 0, stage_seconds


def _run_parallel_named_steps(  # noqa: PLR0913 - explicit parallel pre-push wiring
    root: Path,
    *,
    host_mode: bool,
    steps: Sequence[Tuple[str, Sequence[str]]],
    shared_env: Optional[dict] = None,
    shared_shadow: bool,
    worker_cap: int,
    run_command: Callable[..., int],
    run_capture: Callable[..., Tuple[int, str, str]],
    docker_shadow_command: Callable[..., Sequence[str]],
    docker_shadow_admin_command: Callable[..., Sequence[str]],
    python_executable: str,
    module_name: str,
    service: str,
) -> int:
    """Run named steps in parallel and emit deterministic output."""
    if not steps:
        return 0
    workers = min(int(worker_cap), len(steps))
    if workers <= 1:
        for label, command in steps:
            code = _run_named_step(
                root,
                host_mode=host_mode,
                label=label,
                command=command,
                shared_env=shared_env,
                run_command=run_command,
                docker_shadow_command=docker_shadow_command,
                python_executable=python_executable,
                module_name=module_name,
                service=service,
            )
            if code != 0:
                return code
        return 0
    sys.stdout.write(
        '[pre-push] running {0} template stage(s) in parallel (workers={1})...\n'.format(
            len(steps), workers
        )
    )
    shared_shadow_root, prepare_code = _prepare_shared_shadow_root(
        root=root,
        host_mode=host_mode,
        shared_shadow=shared_shadow,
        batch_label='parallel batch',
        shared_env=shared_env,
        run_command=run_command,
        docker_shadow_admin_command=docker_shadow_admin_command,
        python_executable=python_executable,
        module_name=module_name,
        service=service,
    )
    if prepare_code != 0:
        return int(prepare_code)

    worker_context = {
        'root': root,
        'host_mode': host_mode,
        'shared_env': shared_env,
        'run_capture': run_capture,
        'docker_shadow_command': docker_shadow_command,
        'python_executable': python_executable,
        'module_name': module_name,
        'service': service,
        'shared_shadow_root': shared_shadow_root,
    }
    results = []
    try:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            future_map = {
                pool.submit(
                    _run_parallel_worker,
                    index=idx,
                    label=label,
                    command=command,
                    context=worker_context,
                ): idx
                for idx, (label, command) in enumerate(steps)
            }
            for future in as_completed(future_map):
                results.append(future.result())
    finally:
        _cleanup_shared_shadow_root(
            root=root,
            shadow_root=shared_shadow_root,
            run_command=run_command,
            docker_shadow_admin_command=docker_shadow_admin_command,
            python_executable=python_executable,
            module_name=module_name,
            service=service,
        )

    failure_code = 0
    for _index, label, elapsed, code, stdout, stderr in sorted(results, key=lambda item: item[0]):
        sys.stdout.write('[pre-push] {0} finished in {1:.2f}s\n'.format(label, elapsed))
        _emit_captured_output(stdout, stderr)
        if code != 0 and failure_code == 0:
            failure_code = code
            sys.stdout.write(f'[pre-push] failed at {label} (exit={code})\n')
    return failure_code
