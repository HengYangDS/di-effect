"""Private pre-push serial execution helpers."""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

import time
from typing import TYPE_CHECKING
from typing import Protocol

import _hook.runtime.shadow as hook_shadow_module
import _hook.runtime.timing as hook_timing
from attrs import mutable

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Mapping
    from collections.abc import Sequence
    from pathlib import Path

    from _hook.planning.steps import _HookStep

# ============================================================================
# Private Helpers
# ============================================================================


@mutable
class _SerialShadowState:
    """Mutable reusable shadow-root state for serial pre-push execution."""

    root: str | None = None
    stage_key: str | None = None


class _SerialRuntime(Protocol):
    """Runtime capabilities required by serial shared-shadow execution."""

    service: str
    prepare_docker_shadow: Callable[..., int]
    cleanup_docker_shadow: Callable[..., int]


def _uses_shared_shadow(step: Mapping[str, object]) -> bool:
    """Return whether one serial step can safely reuse one prepared shadow root."""
    return not bool(step.get('host_mode')) and bool(step.get('shared_shadow_safe'))


def _should_prepare_serial_shadow(
    steps: Sequence[Mapping[str, object]],
    index: int,
    *,
    shadow: _SerialShadowState,
) -> bool:
    """Return whether the current step starts a reusable serial shadow segment."""
    return (
        shadow.root is None
        and _uses_shared_shadow(steps[index])
        and hook_shadow_module._count_reusable_shadow_segment(
            steps,
            index,
            can_reuse=_uses_shared_shadow,
        )
        > 1
    )


def _prepare_serial_shadow(
    root: Path,
    *,
    step: Mapping[str, object],
    runtime: _SerialRuntime,
    shared_env: dict | None,
    stage_seconds: dict[str, float],
    shadow: _SerialShadowState,
) -> int:
    """Prepare one reusable serial shadow root and record lifecycle time."""
    shadow.stage_key = str(step.get('stage_key', 'serial_steps'))
    shadow.root, prepare_code, prepare_elapsed = (
        hook_shadow_module._prepare_shared_shadow_root_timed(
            hook_label='pre-push',
            root=root,
            host_mode=False,
            shared_shadow=True,
            batch_label='serial batch',
            shared_env=shared_env,
            service=runtime.service,
            prepare_docker_shadow=runtime.prepare_docker_shadow,
        )
    )
    hook_timing._add_stage_seconds(stage_seconds, shadow.stage_key, prepare_elapsed)
    return int(prepare_code)


def _cleanup_serial_shadow(
    root: Path,
    *,
    runtime: _SerialRuntime,
    stage_seconds: dict[str, float],
    shadow: _SerialShadowState,
) -> None:
    """Clean up one reusable serial shadow root and record lifecycle time."""
    if shadow.root is None:
        return
    pending_stage_key = shadow.stage_key
    cleanup_elapsed = hook_shadow_module._cleanup_shared_shadow_root_timed(
        root=root,
        hook_label='pre-push',
        shadow_root=shadow.root,
        cleanup_docker_shadow=runtime.cleanup_docker_shadow,
        service=runtime.service,
    )
    shadow.root = None
    shadow.stage_key = None
    if pending_stage_key:
        hook_timing._add_stage_seconds(stage_seconds, pending_stage_key, cleanup_elapsed)


def _run_serial_step(
    root: Path,
    *,
    step: _HookStep,
    runtime: _SerialRuntime,
    run_named_step: Callable[..., int],
    shared_env: dict | None,
    stage_seconds: dict[str, float],
    shadow: _SerialShadowState,
) -> int:
    """Run one serial step and record its execution time."""
    reuse_shared_shadow = _uses_shared_shadow(step)
    stage_key = str(step.get('stage_key', 'serial_steps'))
    started = time.monotonic()
    code = run_named_step(
        root,
        host_mode=bool(step.get('host_mode')),
        label=str(step.get('label', 'unnamed step')),
        command=tuple(step.get('command', ()) or ()),
        runtime=runtime,
        shared_env=shared_env,
        soft_fail=bool(step.get('soft_fail', False)),
        shadow_root=shadow.root if reuse_shared_shadow else None,
        reuse_shadow_root=bool(shadow.root and reuse_shared_shadow),
    )
    hook_timing._add_stage_seconds(stage_seconds, stage_key, time.monotonic() - started)
    return int(code)


def _next_uses_shared_shadow(steps: Sequence[_HookStep], index: int) -> bool:
    """Return whether the next serial step continues the shared-shadow segment."""
    return index + 1 < len(steps) and _uses_shared_shadow(steps[index + 1])


def _run_serial_step_iteration(
    root: Path,
    *,
    steps: Sequence[_HookStep],
    index: int,
    runtime: _SerialRuntime,
    run_named_step: Callable[..., int],
    shared_env: dict | None,
    stage_seconds: dict[str, float],
    shadow: _SerialShadowState,
) -> int | None:
    """Run one serial step iteration including shadow lifecycle decisions."""
    step = steps[index]
    if _should_prepare_serial_shadow(steps, index, shadow=shadow):
        prepare_code = _prepare_serial_shadow(
            root,
            step=step,
            runtime=runtime,
            shared_env=shared_env,
            stage_seconds=stage_seconds,
            shadow=shadow,
        )
        if prepare_code != 0:
            return int(prepare_code)
    code = _run_serial_step(
        root,
        step=step,
        runtime=runtime,
        run_named_step=run_named_step,
        shared_env=shared_env,
        stage_seconds=stage_seconds,
        shadow=shadow,
    )
    if shadow.root is not None and not _next_uses_shared_shadow(steps, index):
        _cleanup_serial_shadow(
            root,
            runtime=runtime,
            stage_seconds=stage_seconds,
            shadow=shadow,
        )
    if code != 0:
        return int(code)
    return None


def _run_serial_named_steps(
    root: Path,
    *,
    steps: Sequence[_HookStep],
    runtime: _SerialRuntime,
    run_named_step: Callable[..., int],
    shared_env: dict | None = None,
) -> tuple[int, dict[str, float]]:
    """Run named steps serially and reuse one shared shadow root for eligible segments."""
    stage_seconds: dict[str, float] = {}
    if not steps:
        return 0, stage_seconds
    shadow = _SerialShadowState()
    try:
        for index, _step in enumerate(steps):
            iteration_exit = _run_serial_step_iteration(
                root,
                steps=steps,
                index=index,
                runtime=runtime,
                run_named_step=run_named_step,
                shared_env=shared_env,
                stage_seconds=stage_seconds,
                shadow=shadow,
            )
            if iteration_exit is not None:
                return iteration_exit, stage_seconds
    finally:
        _cleanup_serial_shadow(
            root,
            runtime=runtime,
            stage_seconds=stage_seconds,
            shadow=shadow,
        )
    return 0, stage_seconds
