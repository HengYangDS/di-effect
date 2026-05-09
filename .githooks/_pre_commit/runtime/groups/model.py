"""Private pre-commit grouped execution models."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import TextIO

from di_effect_compat.runtime.attrs import frozen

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
    governance_manifest_rel_path: Optional[str]
    stage_seconds: Dict[str, float]
    runtime: _PreCommitStepGroupRuntime


class _SharedShadowState:
    """Mutable reusable shadow-root state for one grouped run."""

    __slots__ = ('root', 'stage_key')

    def __init__(
        self,
        root: Optional[str] = None,
        stage_key: Optional[str] = None,
    ) -> None:
        self.root = root
        self.stage_key = stage_key


@frozen
class _GroupStepShadowBinding:
    """Shared-shadow binding for one grouped pre-commit step."""

    shadow_root: Optional[str]
    reuse_shadow_root: bool
