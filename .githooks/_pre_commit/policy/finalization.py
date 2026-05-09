"""Private pre-commit policy helpers and bindings."""

# ============================================================================
# Imports
# ============================================================================

from functools import partial
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import Tuple

import _hook.runtime.timing as hook_timing
from _hook.repo.governance import _GovernanceFactsMaterializer

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PreCommitPolicyRuntimeBindings:
    """Bound pre-commit policy helpers for one runtime assembly."""

    should_use_host_pre_commit: Callable[[Path], bool]
    refresh_governance_manifest: Callable[[Path, Sequence[str]], Optional[str]]
    finalize_pre_commit: Callable[..., int]


@frozen
class _PreCommitFinalizeRuntimeConfig:
    """Static pre-commit timing/finalization dependencies."""

    budget_defaults: Sequence[Tuple[str, float, str]]
    timing_default_relative: Path
    hook_timing_enforced: Callable[[], bool]
    shared_finalize_hook: Callable[..., int]
    stderr: TextIO


def _build_pre_commit_policy_runtime_bindings(
    *,
    allow_host_gates: Callable[[], bool],
    force_docker_gates: Callable[[], bool],
    resolve_pre_commit_config_path: Callable[[Path], Path],
    fast_config_relative_name: str,
    pre_commit_command: Callable[..., object],
    materialize_resolved_governance_facts: _GovernanceFactsMaterializer,
    finalize_runtime: _PreCommitFinalizeRuntimeConfig,
) -> _PreCommitPolicyRuntimeBindings:
    """Return typed pre-commit policy bindings for one runtime assembly."""
    return _PreCommitPolicyRuntimeBindings(
        should_use_host_pre_commit=partial(
            _should_use_host_pre_commit,
            allow_host_gates=allow_host_gates,
            force_docker_gates=force_docker_gates,
            resolve_pre_commit_config_path=resolve_pre_commit_config_path,
            fast_config_relative_name=fast_config_relative_name,
            pre_commit_command=pre_commit_command,
        ),
        refresh_governance_manifest=partial(
            _refresh_governance_manifest,
            materialize_resolved_governance_facts=materialize_resolved_governance_facts,
        ),
        finalize_pre_commit=partial(
            _finalize_pre_commit,
            finalize_runtime=finalize_runtime,
        ),
    )


def _should_use_host_pre_commit(
    repo_root: Path,
    *,
    allow_host_gates: Callable[[], bool],
    force_docker_gates: Callable[[], bool],
    resolve_pre_commit_config_path: Callable[[Path], Path],
    fast_config_relative_name: str,
    pre_commit_command: Callable[..., object],
) -> bool:
    """Return whether the default fast lane should use the host toolchain."""
    if allow_host_gates():
        return True
    if force_docker_gates():
        return False
    return (
        resolve_pre_commit_config_path(repo_root).name == fast_config_relative_name
        and pre_commit_command() is not None
    )


def _refresh_governance_manifest(
    repo_root: Path,
    paths: Sequence[str],
    *,
    materialize_resolved_governance_facts: _GovernanceFactsMaterializer,
) -> str:
    """Refresh the governance-facts manifest for one rerun scope and return its path."""
    _payload, governance_manifest_rel_path = materialize_resolved_governance_facts(
        repo_root,
        paths=paths,
    )
    return governance_manifest_rel_path


def _finalize_pre_commit(
    *,
    repo_root: object,
    host_mode: bool,
    staged_paths: object,
    governance_manifest_rel_path: object,
    stage_seconds: Dict[str, float],
    exit_code: int,
    finalize_runtime: _PreCommitFinalizeRuntimeConfig,
) -> int:
    """Persist pre-commit telemetry and apply optional budget enforcement."""
    return finalize_runtime.shared_finalize_hook(
        config=hook_timing._HookTimingFinalizeConfig(
            event='pre_commit_hook',
            hook_label='pre-commit',
            timing_default_relative=finalize_runtime.timing_default_relative,
            timing_enforced=finalize_runtime.hook_timing_enforced(),
            stderr=finalize_runtime.stderr,
        ),
        payload=hook_timing._HookTimingFinalizePayload(
            root=repo_root,
            host_mode=host_mode,
            governance_manifest_rel_path=governance_manifest_rel_path,
            stage_seconds=stage_seconds,
            exit_code=exit_code,
            budget_checks=hook_timing._build_budget_checks(
                budget_defaults=finalize_runtime.budget_defaults,
                stage_seconds=stage_seconds,
            ),
            extra_payload={'staged_count': len(staged_paths)},
        ),
    )
