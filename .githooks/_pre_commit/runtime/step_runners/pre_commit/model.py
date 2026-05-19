"""Private pre-commit command step-runner models."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from collections.abc import Callable
from pathlib import Path

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PreCommitCommandRuntime:
    """Static dependencies for one pre-commit command dispatch."""

    resolve_pre_commit_config_path: Callable[[Path], Path]
    completed_process: Callable[..., subprocess.CompletedProcess]
    build_pre_commit_env: Callable[..., dict]
    use_scoped_pre_commit_runner: Callable[[Path], bool]
    pre_commit_command: Callable[[], list[str] | None]
    docker_pre_commit_config_arg: Callable[[Path, Path], str]
    run_docker_shadow_result: Callable[..., subprocess.CompletedProcess]
    run_with_index_lock_retry_result: Callable[..., subprocess.CompletedProcess]
    scoped_pre_commit_runner_tool_id: str
    docker_gate_service: str


@frozen
class _PreCommitRunSpec:
    """Resolved pre-commit invocation spec for one hook attempt."""

    config_path: Path
    pre_commit_env: dict
    file_args: list[str]
    use_scoped_runner: bool
