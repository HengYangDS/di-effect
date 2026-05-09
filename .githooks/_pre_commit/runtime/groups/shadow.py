"""Private pre-commit grouped shadow helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Sequence

import _hook.runtime.shadow as hook_shadow_module
import _hook.runtime.timing as hook_timing

from _pre_commit.runtime.groups.model import _GroupExecutionContext
from _pre_commit.runtime.groups.model import _SharedShadowState

# ============================================================================
# Private Helpers
# ============================================================================


def _step_host_mode(
    step: Mapping[str, object],
    *,
    host_mode: bool,
    force_docker_mode: bool,
) -> bool:
    """Return the effective host-mode placement for one step."""
    return bool(host_mode or (not force_docker_mode and step.get('host_safe')))


def _uses_shared_shadow(
    step: Mapping[str, object],
    *,
    host_mode: bool,
    force_docker_mode: bool,
) -> bool:
    """Return whether one pre-commit step can reuse one prepared shadow root."""
    return not _step_host_mode(
        step,
        host_mode=host_mode,
        force_docker_mode=force_docker_mode,
    ) and bool(step.get('shared_shadow_safe'))


def _shared_shadow_reuse_count(
    group_steps: Sequence[Mapping[str, object]],
    index: int,
    *,
    host_mode: bool,
    force_docker_mode: bool,
) -> int:
    """Return the remaining reusable-shadow segment length from the current step."""
    return hook_shadow_module._count_reusable_shadow_segment(
        group_steps,
        index,
        can_reuse=lambda step: _uses_shared_shadow(
            step,
            host_mode=host_mode,
            force_docker_mode=force_docker_mode,
        ),
    )


def _prepare_group_shared_shadow(
    *,
    context: _GroupExecutionContext,
    step: Mapping[str, object],
    step_host_mode: bool,
    shared_shadow: _SharedShadowState,
) -> int:
    """Prepare one reusable grouped shadow segment."""
    shared_shadow.stage_key = str(step.get('stage_key', 'hook_stage'))
    shared_shadow.root, prepare_code, prepare_elapsed = (
        hook_shadow_module._prepare_shared_shadow_root_timed(
            hook_label='pre-commit',
            root=context.repo_root,
            host_mode=step_host_mode,
            shared_shadow=True,
            batch_label='semantic batch',
            shared_env=context.runtime.build_semantic_gate_env(
                repo_root=context.repo_root,
                governance_manifest_rel_path=context.governance_manifest_rel_path,
            ),
            service=context.runtime.docker_gate_service,
            prepare_docker_shadow=context.runtime.prepare_docker_shadow,
        )
    )
    hook_timing._add_stage_seconds(
        context.stage_seconds,
        shared_shadow.stage_key,
        prepare_elapsed,
    )
    return int(prepare_code)


def _cleanup_group_shared_shadow(
    *,
    context: _GroupExecutionContext,
    shared_shadow: _SharedShadowState,
) -> None:
    """Clean up one reusable grouped shadow segment."""
    if shared_shadow.root is None:
        return
    cleanup_elapsed = hook_shadow_module._cleanup_shared_shadow_root_timed(
        hook_label='pre-commit',
        root=context.repo_root,
        shadow_root=shared_shadow.root,
        service=context.runtime.docker_gate_service,
        cleanup_docker_shadow=context.runtime.cleanup_docker_shadow,
    )
    if shared_shadow.stage_key:
        hook_timing._add_stage_seconds(
            context.stage_seconds,
            shared_shadow.stage_key,
            cleanup_elapsed,
        )
    shared_shadow.root = None
    shared_shadow.stage_key = None


def _should_prepare_group_shared_shadow(
    group_steps: Sequence[Mapping[str, object]],
    index: int,
    *,
    step: Mapping[str, object],
    host_mode: bool,
    force_docker_mode: bool,
    shared_shadow: _SharedShadowState,
) -> bool:
    """Return whether the current step starts a reusable shared-shadow segment."""
    return (
        shared_shadow.root is None
        and _uses_shared_shadow(
            step,
            host_mode=host_mode,
            force_docker_mode=force_docker_mode,
        )
        and _shared_shadow_reuse_count(
            group_steps,
            index,
            host_mode=host_mode,
            force_docker_mode=force_docker_mode,
        )
        > 1
    )


def _next_group_step_uses_shared_shadow(
    group_steps: Sequence[Mapping[str, object]],
    index: int,
    *,
    host_mode: bool,
    force_docker_mode: bool,
) -> bool:
    """Return whether the next grouped step should keep the shared shadow alive."""
    return index + 1 < len(group_steps) and _uses_shared_shadow(
        group_steps[index + 1],
        host_mode=host_mode,
        force_docker_mode=force_docker_mode,
    )


def _prepare_group_shared_shadow_if_needed(
    group_steps: Sequence[Mapping[str, object]],
    index: int,
    *,
    step: Mapping[str, object],
    step_host_mode: bool,
    context: _GroupExecutionContext,
    shared_shadow: _SharedShadowState,
) -> Optional[int]:
    """Prepare one shared-shadow segment when the current step starts it."""
    if not _should_prepare_group_shared_shadow(
        group_steps,
        index,
        step=step,
        host_mode=step_host_mode,
        force_docker_mode=context.force_docker_mode,
        shared_shadow=shared_shadow,
    ):
        return None
    prepare_code = _prepare_group_shared_shadow(
        context=context,
        step=step,
        step_host_mode=step_host_mode,
        shared_shadow=shared_shadow,
    )
    if prepare_code != 0:
        return int(prepare_code)
    return None


def _step_execution_context(
    context: _GroupExecutionContext,
    *,
    step_host_mode: bool,
) -> _GroupExecutionContext:
    """Return one step-scoped execution context with the effective host-mode placement."""
    return _GroupExecutionContext(
        repo_root=context.repo_root,
        host_mode=step_host_mode,
        force_docker_mode=context.force_docker_mode,
        staged_paths=context.staged_paths,
        governance_manifest_rel_path=context.governance_manifest_rel_path,
        stage_seconds=context.stage_seconds,
        runtime=context.runtime,
    )


def _cleanup_group_shared_shadow_if_idle(
    group_steps: Sequence[Mapping[str, object]],
    index: int,
    *,
    context: _GroupExecutionContext,
    shared_shadow: _SharedShadowState,
) -> None:
    """Clean up one shared shadow after the last reusable grouped step."""
    if shared_shadow.root is None or _next_group_step_uses_shared_shadow(
        group_steps,
        index,
        host_mode=context.host_mode,
        force_docker_mode=context.force_docker_mode,
    ):
        return
    _cleanup_group_shared_shadow(
        context=context,
        shared_shadow=shared_shadow,
    )
