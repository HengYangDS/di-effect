"""Private pre-commit planning runtime bindings."""

# ============================================================================
# Imports
# ============================================================================

from functools import partial
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from _hook.planning.steps import _HookStep
from _hook.planning.steps import _resolve_docker_gate_requirement

from _pre_commit.planning.config import _docker_pre_commit_config_arg
from _pre_commit.planning.config import _pre_commit_command
from _pre_commit.planning.config import _resolve_pre_commit_config_path
from _pre_commit.planning.config import _use_scoped_pre_commit_runner
from _pre_commit.planning.environment import _build_pre_commit_env
from _pre_commit.planning.environment import _build_semantic_gate_env
from _pre_commit.planning.environment import _can_scope_autofix_retry
from _pre_commit.planning.environment import _has_unstaged_overlap
from _pre_commit.planning.environment import _merge_unique_paths
from _pre_commit.planning.step_builders.assembly import _build_pre_commit_steps
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PreCommitPlanningRuntimeBindings:
    """Bound pre-commit planning helpers for one runtime assembly."""

    pre_commit_command: Callable[[], Optional[List[str]]]
    resolve_pre_commit_config_path: Callable[[Path], Path]
    use_scoped_pre_commit_runner: Callable[[Path], bool]
    docker_pre_commit_config_arg: Callable[[Path, Path], str]
    build_pre_commit_env: Callable[..., Dict[str, str]]
    build_semantic_gate_env: Callable[..., Dict[str, str]]
    build_pre_commit_steps: Callable[..., List[_HookStep]]
    merge_unique_paths: Callable[[Sequence[str], Sequence[str]], List[str]]
    has_unstaged_overlap: Callable[[Sequence[str], Sequence[str]], bool]
    can_scope_autofix_retry: Callable[[str], bool]
    resolve_docker_gate_requirement: Callable[..., bool]


def _build_pre_commit_env_bindings(
    *,
    heavy_hook_ids: Sequence[str],
) -> tuple:
    """Return bound environment builders for one pre-commit planning runtime."""
    return (
        partial(
            _build_pre_commit_env,
            governance_manifest_rel_path=None,
            heavy_hook_ids=heavy_hook_ids,
        ),
        partial(
            _build_semantic_gate_env,
            governance_manifest_rel_path=None,
        ),
    )


def _build_pre_commit_step_bindings(
    *,
    hook_name: str,
    emit: Callable[[str], object],
) -> tuple:
    """Return bound step-planning helpers for one pre-commit runtime."""
    return (
        _build_pre_commit_steps,
        partial(
            _resolve_docker_gate_requirement,
            hook_name,
            emit=emit,
        ),
    )


def _build_pre_commit_planning_runtime_bindings(
    *,
    hook_name: str,
    fast_config_relative: Path,
    heavy_hook_ids: Sequence[str],
    emit: Callable[[str], object],
) -> _PreCommitPlanningRuntimeBindings:
    """Return typed pre-commit planning bindings for one runtime assembly."""
    build_pre_commit_env, build_semantic_gate_env = _build_pre_commit_env_bindings(
        heavy_hook_ids=heavy_hook_ids,
    )
    build_pre_commit_steps, resolve_docker_gate_requirement = _build_pre_commit_step_bindings(
        hook_name=hook_name,
        emit=emit,
    )
    return _PreCommitPlanningRuntimeBindings(
        pre_commit_command=_pre_commit_command,
        resolve_pre_commit_config_path=partial(
            _resolve_pre_commit_config_path,
            fast_config_relative=fast_config_relative,
        ),
        use_scoped_pre_commit_runner=partial(
            _use_scoped_pre_commit_runner,
            fast_config_relative=fast_config_relative,
        ),
        docker_pre_commit_config_arg=_docker_pre_commit_config_arg,
        build_pre_commit_env=build_pre_commit_env,
        build_semantic_gate_env=build_semantic_gate_env,
        build_pre_commit_steps=build_pre_commit_steps,
        merge_unique_paths=_merge_unique_paths,
        has_unstaged_overlap=_has_unstaged_overlap,
        can_scope_autofix_retry=_can_scope_autofix_retry,
        resolve_docker_gate_requirement=resolve_docker_gate_requirement,
    )
