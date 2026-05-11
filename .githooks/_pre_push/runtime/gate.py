"""Private pre-push runtime gate helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional
from typing import Sequence

from _hook.planning.steps import _HookStep

from _pre_push.runtime.scope import _ScopePlanResolution
from _pre_push.runtime.state import _finish
from _pre_push.runtime.state import _RunState

# ============================================================================
# Private Helpers
# ============================================================================


def _needs_docker_gate(
    *,
    runtime: object,
    state: _RunState,
    plan_steps: Sequence[_HookStep],
) -> bool:
    """Return whether the resolved pre-push plan needs Docker gate startup."""
    if state.force_docker_mode and not state.host_mode:
        return bool(runtime.has_runnable_steps(plan_steps))
    return bool(
        runtime.resolve_docker_gate_requirement(
            plan_steps,
            host_mode=state.host_mode,
        )
    )


def _materialized_pre_push_steps(
    *,
    runtime: object,
    state: _RunState,
) -> List[_HookStep]:
    """Build the final pre-push steps after Docker readiness is resolved."""
    return list(
        runtime.build_pre_push_steps(
            strict_mode=state.strict_mode,
            run_hardening=state.run_hardening,
            template_checks_required=state.template_checks_required,
            full_policy_required=state.full_policy_required,
            governance_manifest_rel_path=state.governance_manifest_rel_path,
        )
    )


def _prepare_docker_runtime(
    *,
    runtime: object,
    state: _RunState,
    needs_docker_gate: bool,
) -> Optional[int]:
    """Start Docker gate when required and return one early-exit code if needed."""
    if state.host_mode or not needs_docker_gate:
        return None
    started_gate = runtime.monotonic()
    gate_code = runtime.ensure_docker_gate(state.root)
    state.stage_seconds['docker_gate'] = max(0.0, runtime.monotonic() - started_gate)
    runtime.stdout.write(
        '[pre-push] docker gate ready in {:.2f}s\n'.format(state.stage_seconds['docker_gate'])
    )
    if gate_code != 0:
        return _finish(runtime=runtime, state=state, exit_code=gate_code)
    return None


def _resolve_pre_push_docker_runtime(
    *,
    runtime: object,
    state: _RunState,
    scope_plan: _ScopePlanResolution,
) -> Optional[int]:
    """Resolve Docker runtime readiness for one already-planned pre-push run."""
    return _prepare_docker_runtime(
        runtime=runtime,
        state=state,
        needs_docker_gate=_needs_docker_gate(
            runtime=runtime,
            state=state,
            plan_steps=scope_plan.plan_steps or [],
        ),
    )
