"""Private pre-commit semantic step-runner helpers."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Sequence

from _hook.repo.surfaces.command_plane import _build_public_tool_command

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _SemanticActionRuntime:
    """Typed runtime contract for semantic host-or-shadow command execution."""

    run_command: Callable[..., subprocess.CompletedProcess]
    run_docker_shadow_result: Callable[..., subprocess.CompletedProcess]
    docker_gate_service: str


def _build_semantic_action_runtime(
    *,
    run_command: Callable[..., subprocess.CompletedProcess],
    run_docker_shadow_result: Callable[..., subprocess.CompletedProcess],
    docker_gate_service: str,
) -> _SemanticActionRuntime:
    """Build one stable semantic command runtime for host-or-shadow dispatch."""
    return _SemanticActionRuntime(
        run_command=run_command,
        run_docker_shadow_result=run_docker_shadow_result,
        docker_gate_service=str(docker_gate_service),
    )


def _run_semantic_host_or_shadow_command(
    repo_root: Path,
    *,
    host_mode: bool,
    host_command: Sequence[str],
    docker_command: Sequence[str],
    env: Dict[str, str],
    shadow_root: Optional[str],
    reuse_shadow_root: bool,
    runtime: _SemanticActionRuntime,
) -> int:
    """Run one semantic command on host or in shared Docker shadow mode."""
    if host_mode:
        result = runtime.run_command(list(host_command), cwd=repo_root, env=env, capture=False)
        return int(result.returncode)
    return int(
        runtime.run_docker_shadow_result(
            repo_root,
            command=list(docker_command),
            service=runtime.docker_gate_service,
            env=env,
            sync_back='none',
            shadow_root=shadow_root,
            reuse_shadow_root=reuse_shadow_root,
        ).returncode
    )


def _require_governance_manifest(
    governance_manifest_rel_path: Optional[str],
    *,
    action: str,
) -> str:
    """Return one required governance-facts manifest path for hook semantic actions."""
    token = str(governance_manifest_rel_path or '').strip()
    if token:
        return token
    msg = f'{action} requires front-loaded governance facts'
    raise RuntimeError(msg)


def _skill_activation_command(
    *,
    governance_manifest_rel_path: str,
) -> Sequence[str]:
    """Return the tracked public skill-activation command."""
    return _build_public_tool_command(
        'control-plane.check.skill-activation',
        '--governance-facts-manifest',
        governance_manifest_rel_path,
    )


def _run_skill_activation_routing(
    repo_root: Path,
    *,
    host_mode: bool,
    governance_manifest_rel_path: Optional[str] = None,
    shadow_root: Optional[str],
    reuse_shadow_root: bool,
    build_semantic_gate_env: Callable[..., Dict[str, str]],
    runtime: _SemanticActionRuntime,
) -> int:
    """Run tracked skill activation routing for the current changed scope."""
    governance_manifest = _require_governance_manifest(
        governance_manifest_rel_path,
        action='skill activation routing',
    )
    command = _skill_activation_command(governance_manifest_rel_path=governance_manifest)
    return _run_semantic_host_or_shadow_command(
        repo_root,
        host_mode=host_mode,
        host_command=command,
        docker_command=command,
        env=build_semantic_gate_env(
            repo_root=repo_root,
            governance_manifest_rel_path=governance_manifest,
        ),
        shadow_root=shadow_root,
        reuse_shadow_root=reuse_shadow_root,
        runtime=runtime,
    )
