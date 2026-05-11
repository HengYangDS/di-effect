"""Private pre-commit grouped execution helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence

from _hook.planning.steps import _HookStep

from _pre_commit.runtime.groups.dispatch import _run_group_step_timed
from _pre_commit.runtime.groups.model import _GroupExecutionContext
from _pre_commit.runtime.groups.model import _PreCommitStepGroupRuntime
from _pre_commit.runtime.groups.model import _SharedShadowState
from _pre_commit.runtime.groups.shadow import _cleanup_group_shared_shadow
from _pre_commit.runtime.groups.shadow import _cleanup_group_shared_shadow_if_idle
from _pre_commit.runtime.groups.shadow import _prepare_group_shared_shadow_if_needed
from _pre_commit.runtime.groups.shadow import _step_execution_context
from _pre_commit.runtime.groups.shadow import _step_host_mode

# ============================================================================
# Private Helpers
# ============================================================================


def _build_step_group_runtime(runtime: object) -> _PreCommitStepGroupRuntime:
    """Project the control runtime into the grouped-step execution carrier."""
    return _PreCommitStepGroupRuntime(
        stdout=runtime.stdout,
        monotonic=runtime.monotonic,
        build_semantic_gate_env=runtime.build_semantic_gate_env,
        run_root_artifact_heal=runtime.run_root_artifact_heal,
        run_root_artifact_policy=runtime.run_root_artifact_policy,
        run_skill_activation_routing=runtime.run_skill_activation_routing,
        run_pre_commit_with_autofix=runtime.run_pre_commit_with_autofix,
        docker_gate_service=runtime.docker_gate_service,
        prepare_docker_shadow=runtime.prepare_docker_shadow,
        cleanup_docker_shadow=runtime.cleanup_docker_shadow,
    )


def _run_prepared_group_step_iteration(
    group_steps: Sequence[_HookStep],
    index: int,
    *,
    step: _HookStep,
    step_host_mode: bool,
    context: _GroupExecutionContext,
    shared_shadow: _SharedShadowState,
) -> int:
    """Run one already-prepared grouped step and clean up shadow state when idle."""
    code = _run_group_step_timed(
        step=step,
        context=_step_execution_context(
            context,
            step_host_mode=step_host_mode,
        ),
        shared_shadow_root=shared_shadow.root,
    )
    _cleanup_group_shared_shadow_if_idle(
        group_steps,
        index,
        context=context,
        shared_shadow=shared_shadow,
    )
    return int(code)


def _run_group_step_iteration(
    group_steps: Sequence[_HookStep],
    index: int,
    *,
    step: _HookStep,
    context: _GroupExecutionContext,
    shared_shadow: _SharedShadowState,
) -> int:
    """Run one grouped-step iteration including shared-shadow lifecycle hooks."""
    step_host_mode = _step_host_mode(
        step,
        host_mode=context.host_mode,
        force_docker_mode=context.force_docker_mode,
    )
    prepare_exit = _prepare_group_shared_shadow_if_needed(
        group_steps,
        index,
        step=step,
        step_host_mode=step_host_mode,
        context=context,
        shared_shadow=shared_shadow,
    )
    if prepare_exit is not None:
        return int(prepare_exit)
    return _run_prepared_group_step_iteration(
        group_steps,
        index,
        step=step,
        step_host_mode=step_host_mode,
        context=context,
        shared_shadow=shared_shadow,
    )


def _run_one_pre_commit_step_group(
    *,
    group_steps: Sequence[_HookStep],
    context: _GroupExecutionContext,
) -> int:
    """Run one pre-commit step group with shared-shadow reuse when safe."""
    shared_shadow = _SharedShadowState()
    try:
        for index, step in enumerate(group_steps):
            code = _run_group_step_iteration(
                group_steps,
                index,
                step=step,
                context=context,
                shared_shadow=shared_shadow,
            )
            if code != 0:
                return int(code)
    finally:
        _cleanup_group_shared_shadow(
            context=context,
            shared_shadow=shared_shadow,
        )
    return 0


def _run_pre_commit_step_groups(
    repo_root: Path,
    *,
    runnable_steps: Mapping[str, Sequence[_HookStep]],
    host_mode: bool,
    force_docker_mode: bool,
    staged_paths: Sequence[str],
    governance_manifest_rel_path: Optional[str],
    stage_seconds: Dict[str, float],
    runtime: _PreCommitStepGroupRuntime,
) -> int:
    """Run grouped pre-commit steps and reuse one prepared shadow root when safe."""
    context = _GroupExecutionContext(
        repo_root=repo_root,
        host_mode=host_mode,
        force_docker_mode=force_docker_mode,
        staged_paths=staged_paths,
        governance_manifest_rel_path=governance_manifest_rel_path,
        stage_seconds=stage_seconds,
        runtime=runtime,
    )
    for group, group_steps in runnable_steps.items():
        if not group_steps:
            continue
        context.runtime.stdout.write(
            f'[pre-commit][{group}] running {len(group_steps)} step(s)...\n'
        )
        code = _run_one_pre_commit_step_group(
            group_steps=group_steps,
            context=context,
        )
        if code != 0:
            return int(code)
    return 0
