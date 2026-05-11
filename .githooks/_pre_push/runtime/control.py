"""Pre-push control helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set
from typing import TextIO
from typing import Tuple

from _hook.planning.steps import _HookStep

from _pre_push.runtime.gate import _materialized_pre_push_steps
from _pre_push.runtime.gate import _resolve_pre_push_docker_runtime
from _pre_push.runtime.groups.execution import _build_group_execution_context
from _pre_push.runtime.groups.execution import _run_step_groups
from _pre_push.runtime.scope import _resolve_scope_and_plan
from _pre_push.runtime.scope import _ScopePlanResolution
from _pre_push.runtime.state import _build_state
from _pre_push.runtime.state import _finish
from _pre_push.runtime.state import _RunState
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PrePushRuntime:
    """Static runtime surface consumed by pre-push control orchestration."""

    repo_root: Callable[[], Path]
    allow_host_gates: Callable[[], bool]
    force_docker_gates: Callable[[], bool]
    monotonic: Callable[[], float]
    stdout: TextIO
    stderr: TextIO
    finalize_pre_push: Callable[..., int]
    run_primary_worktree_guard: Callable[[Path], int]
    reap_stale_index_lock: Callable[[Path], bool]
    read_push_stdin: Callable[[], str]
    run_push_branch_policy: Callable[[str], int]
    resolve_template_check_scope: Callable[[Path], Tuple[Optional[Set[str]], bool]]
    resolve_template_check_scope_from_payload: Callable[
        [Path, str], Tuple[Optional[Set[str]], bool]
    ]
    materialize_resolved_governance_facts: Callable[..., Tuple[Dict[str, object], str]]
    build_shared_env: Callable[..., Dict[str, str]]
    build_pre_push_steps: Callable[..., List[_HookStep]]
    emit_execution_plan: Callable[..., object]
    has_runnable_steps: Callable[[Sequence[_HookStep]], bool]
    resolve_docker_gate_requirement: Callable[..., bool]
    ensure_docker_gate: Callable[[Path], int]
    git_ops_guard: Callable[..., object]
    pre_push_guard: Callable[..., object]
    runnable_group_steps: Callable[[Sequence[_HookStep]], Mapping[str, Sequence[_HookStep]]]
    materialize_group_steps: Callable[..., List[_HookStep]]
    parallel_named_commands: Callable[..., List[Tuple[str, Sequence[str]]]]
    run_parallel_named_steps: Callable[..., int]
    run_serial_named_steps: Callable[..., Tuple[int, Dict[str, float]]]
    git_ops_guard_relative: Path


def _finish_skipped_run(
    *,
    runtime: _PrePushRuntime,
    state: _RunState,
    skip_message: str,
) -> int:
    """Finalize one pre-push run that was skipped by explicit operator request."""
    runtime.stdout.write(skip_message)
    return _finish(runtime=runtime, state=state, exit_code=0)


def _run_scope_planned_flow(
    *,
    runtime: _PrePushRuntime,
    state: _RunState,
    scope_plan: _ScopePlanResolution,
) -> int:
    """Run Docker setup and step groups for one already-resolved scope plan."""
    docker_early_exit = _resolve_pre_push_docker_runtime(
        runtime=runtime,
        state=state,
        scope_plan=scope_plan,
    )
    if docker_early_exit is not None:
        return int(docker_early_exit)
    return _run_step_groups(
        context=_build_group_execution_context(
            runtime=runtime,
            state=state,
            shared_env=scope_plan.shared_env or {},
        ),
        steps=_materialized_pre_push_steps(runtime=runtime, state=state),
    )


def _run_main(
    *,
    runtime: _PrePushRuntime,
    started_total: float,
    strict_mode: bool,
    run_hardening: bool,
    skip_requested: bool,
    skip_message: str,
) -> int:
    """Run the private pre-push orchestration from the assembled runtime."""
    state = _build_state(
        runtime=runtime,
        started_total=started_total,
        strict_mode=strict_mode,
        run_hardening=run_hardening,
    )
    if skip_requested:
        return _finish_skipped_run(
            runtime=runtime,
            state=state,
            skip_message=skip_message,
        )
    scope_plan = _resolve_scope_and_plan(runtime=runtime, state=state)
    if scope_plan.early_exit is not None:
        return int(scope_plan.early_exit)
    return _run_scope_planned_flow(
        runtime=runtime,
        state=state,
        scope_plan=scope_plan,
    )
