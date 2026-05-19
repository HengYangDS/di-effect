"""Private pre-commit grouped execution models."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Sequence
from pathlib import Path
from typing import TextIO

from di_effect_foundation.runtime.attrs import frozen
from di_effect_foundation.runtime.attrs import mutable

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PreCommitStepGroupRuntime:
    """Static dependencies for grouped pre-commit step execution."""

    stdout: TextIO
    monotonic: Callable[[], float]
    build_semantic_gate_env: Callable[..., dict]
    run_root_artifact_heal: Callable[..., int]
    run_root_artifact_policy: Callable[..., int]
    run_skill_activation_routing: Callable[..., int]
    run_pre_commit_with_autofix: Callable[..., int]
    docker_gate_service: str
    prepare_docker_shadow: Callable[..., int]
    cleanup_docker_shadow: Callable[..., int]


@frozen
class _GroupExecutionContext:
    """Shared execution context for one grouped pre-commit run."""

    repo_root: Path
    host_mode: bool
    force_docker_mode: bool
    staged_paths: Sequence[str]
    governance_manifest_rel_path: str | None
    stage_seconds: dict[str, float]
    runtime: _PreCommitStepGroupRuntime


@mutable
class _SharedShadowState:
    """Mutable reusable shadow-root state for one grouped run."""

    root: str | None = None
    stage_key: str | None = None


@frozen
class _GroupStepShadowBinding:
    """Shared-shadow binding for one grouped pre-commit step."""

    shadow_root: str | None
    reuse_shadow_root: bool
