"""Private pre-push grouped execution helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

import _hook.runtime.timing as hook_timing
from _hook.planning.steps import _HookStep

from _pre_push.runtime.state import _finish
from _pre_push.runtime.state import _RunState
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PrePushGroupExecutionContext:
    """Shared execution context for one pre-push grouped run."""

    runtime: object
    state: _RunState
    shared_env: Dict[str, str]


def _build_group_execution_context(
    *,
    runtime: object,
    state: _RunState,
    shared_env: Dict[str, str],
) -> _PrePushGroupExecutionContext:
    """Build one shared pre-push grouped execution context."""
    return _PrePushGroupExecutionContext(
        runtime=runtime,
        state=state,
        shared_env=dict(shared_env),
    )


def _run_parallel_group_steps(
    *,
    context: _PrePushGroupExecutionContext,
    runtime_steps: Sequence[_HookStep],
) -> Optional[int]:
    """Run one fully parallel-safe pre-push step group."""
    runtime = context.runtime
    state = context.state
    group_host_mode = all(bool(step.get('host_mode')) for step in runtime_steps)
    started_parallel = runtime.monotonic()
    code = runtime.run_parallel_named_steps(
        state.root,
        host_mode=group_host_mode,
        steps=runtime.parallel_named_commands(runtime_steps, host_mode=group_host_mode),
        shared_env=context.shared_env,
        shared_shadow=(not group_host_mode)
        and all(bool(step.get('shared_shadow_safe')) for step in runtime_steps),
    )
    hook_timing._add_stage_seconds(
        state.stage_seconds,
        str(runtime_steps[0].get('stage_key', 'template_steps')),
        max(0.0, runtime.monotonic() - started_parallel),
    )
    if code != 0:
        return _finish(runtime=runtime, state=state, exit_code=code)
    return None


def _run_serial_group_steps(
    *,
    context: _PrePushGroupExecutionContext,
    runtime_steps: Sequence[_HookStep],
) -> Optional[int]:
    """Run one serialized pre-push step group and record per-stage timings."""
    serial_code, serial_stage_seconds = context.runtime.run_serial_named_steps(
        context.state.root,
        steps=runtime_steps,
        shared_env=context.shared_env,
    )
    for stage_key, elapsed in serial_stage_seconds.items():
        hook_timing._add_stage_seconds(context.state.stage_seconds, stage_key, elapsed)
    if serial_code != 0:
        return _finish(
            runtime=context.runtime,
            state=context.state,
            exit_code=serial_code,
        )
    return None


def _run_group_steps(
    *,
    context: _PrePushGroupExecutionContext,
    runtime_steps: Sequence[_HookStep],
) -> Optional[int]:
    """Run one materialized step group using parallel or serial execution."""
    if len(runtime_steps) > 1 and all(bool(step.get('parallel_safe')) for step in runtime_steps):
        return _run_parallel_group_steps(
            context=context,
            runtime_steps=runtime_steps,
        )
    return _run_serial_group_steps(
        context=context,
        runtime_steps=runtime_steps,
    )


def _materialize_group_runtime_steps(
    *,
    context: _PrePushGroupExecutionContext,
    group: str,
    group_steps: Sequence[_HookStep],
) -> List[_HookStep]:
    """Materialize one named group into executable pre-push runtime steps."""
    return list(
        context.runtime.materialize_group_steps(
            group,
            group_steps,
            default_host_mode=context.state.host_mode,
            force_docker_mode=context.state.force_docker_mode,
        )
    )


def _run_group_iteration(
    *,
    context: _PrePushGroupExecutionContext,
    group: str,
    group_steps: Sequence[_HookStep],
) -> Optional[int]:
    """Run one named pre-push step group inside the active guards."""
    context.runtime.stdout.write(f'[pre-push][{group}] running {len(group_steps)} step(s)...\n')
    runtime_steps = _materialize_group_runtime_steps(
        context=context,
        group=group,
        group_steps=group_steps,
    )
    return _run_group_steps(
        context=context,
        runtime_steps=runtime_steps,
    )


def _finish_timeout(
    *,
    runtime: object,
    state: object,
) -> int:
    """Finalize one pre-push run that timed out on the git-ops guard."""
    runtime.stderr.write(
        'ERROR: Timed out waiting for git operations guard lock '
        f'({runtime.git_ops_guard_relative.as_posix()}).\n'
    )
    return _finish(runtime=runtime, state=state, exit_code=2)


def _finish_success(
    *,
    runtime: object,
    state: object,
) -> int:
    """Finalize one successful pre-push run and emit total elapsed time."""
    final_code = _finish(runtime=runtime, state=state, exit_code=0)
    runtime.stdout.write('[pre-push] total {:.2f}s\n'.format(state.stage_seconds['total']))
    return final_code


def _run_guarded_group_iterations(
    *,
    context: _PrePushGroupExecutionContext,
    steps: Sequence[_HookStep],
) -> Optional[int]:
    """Run grouped iterations under the git and pre-push guards."""
    with context.runtime.git_ops_guard(context.state.root), context.runtime.pre_push_guard(
        context.state.root
    ):
        for group, group_steps in context.runtime.runnable_group_steps(steps).items():
            if not group_steps:
                continue
            group_exit = _run_group_iteration(
                context=context,
                group=group,
                group_steps=group_steps,
            )
            if group_exit is not None:
                return group_exit
    return None


def _run_step_groups(
    *,
    context: _PrePushGroupExecutionContext,
    steps: Sequence[_HookStep],
) -> int:
    """Run materialized step groups and finalize the guarded pre-push flow."""
    try:
        group_exit = _run_guarded_group_iterations(
            context=context,
            steps=steps,
        )
    except TimeoutError:
        return _finish_timeout(runtime=context.runtime, state=context.state)
    if group_exit is not None:
        return int(group_exit)
    return _finish_success(runtime=context.runtime, state=context.state)
