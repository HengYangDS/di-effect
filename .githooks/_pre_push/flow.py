#!/usr/bin/env python
"""Private pre-push planning and shared-environment helpers.

Responsibility: centralize step-plan construction and changed-file manifest env shaping.
Usage: imported only by the sibling pre-push entrypoint.
Boundary: in-memory plan/env assembly only; no subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import FrozenSet
from typing import List
from typing import Optional
from typing import Set

from _hook.repo_loaders import load_execution_boundary_policy
from _hook.steps import build_hook_step

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

MCP_EVENT_LOG_PATH_ENV = 'DI_EFFECT_MCP_EVENT_LOG_PATH'
_MCP_EVENT_LOG_RELATIVE = 'var/tools/mcp/events.jsonl'

# ============================================================================
# Private Helpers
# ============================================================================


def _pre_push_host_safe_step_ids() -> FrozenSet[str]:
    """Return the current-worktree set of host-safe pre-push step ids."""
    module = load_execution_boundary_policy()
    raw = getattr(module, 'PRE_PUSH_HOST_SAFE_STEPS', ())
    return frozenset(str(step).strip() for step in raw if str(step).strip())


def _build_shared_env(
    root: Path,
    changed_files: Optional[Set[str]],
    *,
    manifest_env: str,
    write_changed_files_manifest: Callable[[Path, Optional[Set[str]]], Optional[str]],
) -> Dict[str, str]:
    """Build shared child-process env and include changed-file manifest when available."""
    env = dict(os.environ)
    manifest_rel_path = write_changed_files_manifest(root, changed_files)
    if manifest_rel_path:
        env[manifest_env] = manifest_rel_path
    event_log_path = root / _MCP_EVENT_LOG_RELATIVE
    if event_log_path.is_file():
        env[MCP_EVENT_LOG_PATH_ENV] = _MCP_EVENT_LOG_RELATIVE
    return env


def _build_pre_push_steps(
    *,
    strict_mode: bool,
    run_hardening: bool,
    template_checks_required: bool,
    docker_python: str,
    python_executable: str,
    universal_gate_enforced: bool,
    universal_gate_enforce_env: str,
) -> List[dict]:
    """Build grouped pre-push step payloads."""

    def _host_safe(step_id: str) -> bool:
        return str(step_id or '').strip() in _pre_push_host_safe_step_ids()

    strict_detail = 'strict mode requested' if strict_mode else 'strict mode not requested'
    hardening_detail = (
        'strict or hardening mode requested' if run_hardening else 'hardening mode not requested'
    )
    integration_detail = (
        'strict mode owns semantic validation'
        if strict_mode
        else 'template-sensitive changes present'
        if template_checks_required
        else 'no template-sensitive changes'
    )
    return [
        build_hook_step(
            step_id='universal_gate',
            label='universal gate',
            group='semantic',
            enabled=False,
            detail='authoritative semantic routing',
            host_safe=_host_safe('universal_gate'),
            stage_key='serial_steps',
            command_host=[
                python_executable,
                '-m',
                'scripts.run.run_universal_gate',
                '--stage',
                'push',
                '--source',
                'hook_pre_push',
                '--execute',
            ],
            command_docker=[
                docker_python,
                '-m',
                'scripts.run.run_universal_gate',
                '--stage',
                'push',
                '--source',
                'hook_pre_push',
                '--execute',
            ],
            parallel_safe=False,
            shared_shadow_safe=True,
        ),
        build_hook_step(
            step_id='collaboration_hardening_check',
            label='collaboration hardening check',
            group='structural',
            enabled=run_hardening,
            detail=hardening_detail,
            host_safe=_host_safe('collaboration_hardening_check'),
            stage_key='serial_steps',
            command_host=[
                python_executable,
                '-m',
                'scripts.maintenance.harden_collaboration',
                '--no-refresh-cli-metadata',
                '--fail-on-open',
            ],
            command_docker=[
                docker_python,
                '-m',
                'scripts.maintenance.harden_collaboration',
                '--no-refresh-cli-metadata',
                '--fail-on-open',
            ],
        ),
        build_hook_step(
            step_id='universal_gate_mirror',
            label='universal gate mirror',
            group='semantic',
            enabled=True,
            detail=(
                f'enforced via {universal_gate_enforce_env}=1'
                if universal_gate_enforced
                else 'observe-only semantic routing'
            ),
            host_safe=_host_safe('universal_gate_mirror'),
            shared_shadow_safe=True,
            stage_key='serial_steps',
            soft_fail=not universal_gate_enforced,
            command_host=[
                python_executable,
                '-m',
                'scripts.run.run_universal_gate',
                '--stage',
                'push',
                '--source',
                'hook_pre_push',
            ],
            command_docker=[
                docker_python,
                '-m',
                'scripts.run.run_universal_gate',
                '--stage',
                'push',
                '--source',
                'hook_pre_push',
            ],
        ),
        build_hook_step(
            step_id='policy_fast_changed_only',
            label='policy changed-only check',
            group='semantic',
            enabled=strict_mode,
            detail=strict_detail,
            host_safe=_host_safe('policy_fast_changed_only'),
            stage_key='serial_steps',
            command_host=[
                python_executable,
                '-m',
                'scripts.run.run_policy',
                '--mode',
                'local',
                '--changed-only',
            ],
            command_docker=[
                docker_python,
                '-m',
                'scripts.run.run_policy',
                '--mode',
                'local',
                '--changed-only',
            ],
        ),
        build_hook_step(
            step_id='changed_tests_fast',
            label='changed tests fast check',
            group='semantic',
            enabled=strict_mode,
            detail=strict_detail,
            host_safe=_host_safe('changed_tests_fast'),
            stage_key='serial_steps',
            command_host=[
                python_executable,
                '-m',
                'scripts.run.run_changed_tests',
                '--fast',
                '--fallback',
                'none',
            ],
            command_docker=[
                docker_python,
                '-m',
                'scripts.run.run_changed_tests',
                '--fast',
                '--fallback',
                'none',
            ],
        ),
        build_hook_step(
            step_id='hosted_ci_template_sync_check',
            label='hosted CI template sync check',
            group='integration',
            enabled=strict_mode or template_checks_required,
            detail=integration_detail,
            host_safe=_host_safe('hosted_ci_template_sync_check'),
            parallel_safe=True,
            shared_shadow_safe=True,
            stage_key='template_steps',
            command_host=[
                python_executable,
                '-m',
                'scripts.sync.sync_ci_templates',
                '--target',
                'github,gitlab',
                '--check',
            ],
            command_docker=[
                docker_python,
                '-m',
                'scripts.sync.sync_ci_templates',
                '--target',
                'github,gitlab',
                '--check',
            ],
        ),
        build_hook_step(
            step_id='hosted_ci_template_logic_consistency',
            label='hosted CI template logic consistency',
            group='integration',
            enabled=strict_mode or template_checks_required,
            detail=integration_detail,
            host_safe=_host_safe('hosted_ci_template_logic_consistency'),
            parallel_safe=True,
            shared_shadow_safe=True,
            stage_key='template_steps',
            command_host=[
                python_executable,
                '-m',
                'scripts.checks.check_ci_template_consistency',
            ],
            command_docker=[
                docker_python,
                '-m',
                'scripts.checks.check_ci_template_consistency',
            ],
        ),
    ]
