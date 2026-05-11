"""Private pre-commit grouped step dispatch helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Optional

import _hook.runtime.timing as hook_timing
from _hook.planning.steps import _HookStep

from _pre_commit.runtime.groups.model import _GroupExecutionContext
from _pre_commit.runtime.groups.model import _GroupStepShadowBinding
from _pre_commit.runtime.groups.model import _PreCommitStepGroupRuntime
from _pre_commit.runtime.groups.shadow import _uses_shared_shadow

# ============================================================================
# Private Helpers
# ============================================================================


def _group_step_token(step: Mapping[str, object]) -> str:
    """Return the canonical dispatch token for one grouped pre-commit step."""
    step_id = str(step.get('step_id', '') or '').strip()
    if step_id:
        return step_id
    return str(step.get('label', '') or '').strip().replace('-', '_').replace(' ', '_')


def _group_step_shadow_binding(
    step: Mapping[str, object],
    *,
    host_mode: bool,
    force_docker_mode: bool,
    shared_shadow_root: Optional[str],
) -> _GroupStepShadowBinding:
    """Return the effective shadow binding for one grouped step."""
    reuse_shadow_root = bool(
        shared_shadow_root
        and _uses_shared_shadow(
            step,
            host_mode=host_mode,
            force_docker_mode=force_docker_mode,
        )
    )
    return _GroupStepShadowBinding(
        shadow_root=shared_shadow_root if reuse_shadow_root else None,
        reuse_shadow_root=reuse_shadow_root,
    )


def _run_root_artifact_group_step(
    step_key: str,
    repo_root: Path,
    *,
    host_mode: bool,
    runtime: _PreCommitStepGroupRuntime,
) -> Optional[int]:
    """Run one root-artifact step when the token matches that family."""
    if step_key == 'root_artifact_heal':
        return int(runtime.run_root_artifact_heal(repo_root, host_mode=host_mode))
    if step_key == 'root_artifact_policy':
        return int(runtime.run_root_artifact_policy(repo_root, host_mode=host_mode))
    return None


def _run_semantic_group_step(
    step_key: str,
    *,
    context: _GroupExecutionContext,
    shadow_binding: _GroupStepShadowBinding,
) -> int:
    """Run one semantic grouped pre-commit step."""
    if step_key == 'skill_activation_routing':
        return int(
            context.runtime.run_skill_activation_routing(
                context.repo_root,
                host_mode=context.host_mode,
                governance_manifest_rel_path=context.governance_manifest_rel_path,
                shadow_root=shadow_binding.shadow_root,
                reuse_shadow_root=shadow_binding.reuse_shadow_root,
            )
        )
    return int(
        context.runtime.run_pre_commit_with_autofix(
            context.repo_root,
            host_mode=context.host_mode,
            staged_paths=context.staged_paths,
            governance_manifest_rel_path=context.governance_manifest_rel_path,
            shadow_root=shadow_binding.shadow_root,
            reuse_shadow_root=shadow_binding.reuse_shadow_root,
        )
    )


def _run_group_step(
    *,
    step: _HookStep,
    context: _GroupExecutionContext,
    shared_shadow_root: Optional[str],
) -> int:
    """Run one grouped pre-commit step."""
    step_key = _group_step_token(step)
    root_artifact_code = _run_root_artifact_group_step(
        step_key,
        context.repo_root,
        host_mode=context.host_mode,
        runtime=context.runtime,
    )
    if root_artifact_code is not None:
        return int(root_artifact_code)
    return _run_semantic_group_step(
        step_key,
        context=context,
        shadow_binding=_group_step_shadow_binding(
            step,
            host_mode=context.host_mode,
            force_docker_mode=context.force_docker_mode,
            shared_shadow_root=shared_shadow_root,
        ),
    )


def _run_group_step_timed(
    *,
    step: _HookStep,
    context: _GroupExecutionContext,
    shared_shadow_root: Optional[str],
) -> int:
    """Run one grouped step and record timing output."""
    stage_key = str(step.get('stage_key', 'hook_stage'))
    label = str(step.get('label', 'unnamed step'))
    started_step = context.runtime.monotonic()
    code = _run_group_step(
        step=step,
        context=context,
        shared_shadow_root=shared_shadow_root,
    )
    elapsed = context.runtime.monotonic() - started_step
    hook_timing._add_stage_seconds(context.stage_seconds, stage_key, elapsed)
    context.runtime.stdout.write(f'[pre-commit] {label} finished in {elapsed:.2f}s\n')
    return int(code)
