"""Private pre-commit planning step assembly helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import List
from typing import Sequence

from _hook.planning.steps import _HookStep
from _hook.repo.surfaces.policy import load_execution_boundary_step_ids

from _pre_commit.planning.step_builders.details import _pre_commit_semantic_details
from _pre_commit.planning.step_builders.root_artifacts import _root_artifact_steps
from _pre_commit.planning.step_builders.semantic import _pre_commit_hook_step
from _pre_commit.planning.step_builders.semantic import _semantic_routing_step

# ============================================================================
# Private Helpers
# ============================================================================


def _load_host_safe_predicate(*, policy_key: str) -> Callable[[str], bool]:
    """Return one host-safe step predicate for one execution-boundary policy key."""
    host_safe_step_ids = load_execution_boundary_step_ids(policy_key)
    return lambda step_id: str(step_id or '').strip() in host_safe_step_ids


def _semantic_steps(
    *,
    has_staged_paths: bool,
    semantic_details: object,
    host_safe: Callable[[str], bool],
) -> List[_HookStep]:
    """Return semantic routing, mirror, and pre-commit hook steps."""
    return [
        _semantic_routing_step(
            enabled=has_staged_paths,
            detail=semantic_details.routing,
        ),
        _pre_commit_hook_step(
            enabled=semantic_details.semantic_enabled,
            detail=semantic_details.semantic,
            host_safe=host_safe,
        ),
    ]


def _build_pre_commit_steps(
    *,
    staged_paths: Sequence[str],
    config_exists: bool,
    root_artifact_required: bool,
) -> List[_HookStep]:
    """Build the pre-commit execution plan."""
    host_safe = _load_host_safe_predicate(policy_key='PRE_COMMIT_HOST_SAFE_STEPS')
    has_staged_paths = bool(staged_paths)
    semantic_details = _pre_commit_semantic_details(
        has_staged_paths=has_staged_paths,
        config_exists=config_exists,
    )
    steps = _root_artifact_steps(
        root_artifact_required=root_artifact_required,
        host_safe=host_safe,
    )
    steps.extend(
        _semantic_steps(
            has_staged_paths=has_staged_paths,
            semantic_details=semantic_details,
            host_safe=host_safe,
        )
    )
    return steps
