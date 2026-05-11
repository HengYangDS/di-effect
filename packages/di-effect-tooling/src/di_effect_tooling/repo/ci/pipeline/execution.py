"""CI pipeline execution helpers.

Responsibility: enforce docker-gate policy, apply pipeline env overrides, and execute selected CI steps.
Usage: import from the CI pipeline control runtime and focused package tests.
Boundary: runtime environment and step execution only; no CLI parsing or step planning.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import time
from pathlib import Path
from typing import Dict
from typing import List

import di_effect_tooling.process.control_plane_env as control_plane_env
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.env.hosted_ci import is_hosted_ci_environment
from di_effect_tooling.repo.hooks.settings.model import HOOKS_ENV
from di_effect_tooling.repo.hooks.settings.runtime import hook_runtime_uses_host
from di_effect_tooling.repo.policy.model.constants import POLICY_SKIP_HOSTED_CI_ENV
from di_effect_tooling.repo.runtime.changed_scope.frontloading import (
    bind_frontloaded_governance_facts_env,
)
from di_effect_tooling.repo.runtime.changed_scope.frontloading import (
    materialize_changed_scope_governance_facts_and_bind_env,
)
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_CI_GATE_SERVICE
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_REL
from di_effect_tooling.workflow.execution.support.steps import run_labeled_steps_with_records

# ============================================================================
# Types and Constants
# ============================================================================

DOCKER_GATE_MARKER_ENV = 'DI_EFFECT_IN_DOCKER_GATE'
_FAST_SCOPE_MANIFEST_DIR = Path('var') / 'tmp' / 'ci' / 'pipeline'

# ============================================================================
# Public API
# ============================================================================


def apply_pipeline_env_overrides(env: Dict[str, str]) -> Dict[str, str]:
    """Apply CI-pipeline env overrides for downstream orchestration steps."""
    effective = dict(env)
    effective[POLICY_SKIP_HOSTED_CI_ENV] = '1'
    return effective


def bind_fast_governance_scope(env: Dict[str, str], *, root: Path) -> Dict[str, str]:
    """Materialize and bind one canonical governance-facts manifest for fast CI runs."""
    effective = dict(env)
    bound_manifest = control_plane_env.governance_facts_manifest_value(effective)
    bound_authority = control_plane_env.changed_scope_authority_value(effective)
    if (
        bound_manifest
        and bound_authority == control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY
    ):
        bind_frontloaded_governance_facts_env(effective, bound_manifest, root=root)
        return effective
    manifest_path = _FAST_SCOPE_MANIFEST_DIR / (
        f'governance-facts-{os.getpid()}-{int(time.time() * 1000000)}.json'
    )
    try:
        materialize_changed_scope_governance_facts_and_bind_env(
            effective,
            root=root,
            output_path=manifest_path,
            working_tree_scope=True,
            include_untracked=True,
        )
    except RuntimeError:
        if not bound_manifest:
            raise
        bind_frontloaded_governance_facts_env(effective, bound_manifest, root=root)
    return effective


def run_selected_steps(steps: List[Dict[str, object]], *, env: Dict[str, str], cwd: Path) -> int:
    """Run selected CI steps while preserving optional-step behavior."""
    records, failure_code = run_labeled_steps_with_records(
        steps,
        cwd=cwd,
        env=env,
        continue_on_failure=False,
    )
    _emit_optional_step_warnings(records)
    return failure_code


def enforce_docker_gate_policy() -> None:
    """Enforce docker-gate execution for local developer invocations."""
    if hook_runtime_uses_host():
        return
    if os.environ.get(DOCKER_GATE_MARKER_ENV) == '1':
        return
    if is_hosted_ci_environment():
        return

    compose_hint = f'docker compose --project-name {AUTONOMY_COMPOSE_PROJECT_NAME} -f {AUTONOMY_COMPOSE_REL} up -d {AUTONOMY_CI_GATE_SERVICE}'
    exec_hint = (
        'docker compose --project-name '
        f'{AUTONOMY_COMPOSE_PROJECT_NAME} -f {AUTONOMY_COMPOSE_REL} exec -T {AUTONOMY_CI_GATE_SERVICE} di-effect ci pipeline --mode fast'
    )
    message = (
        'Local CI pipeline must run inside Docker gate. '
        f'Start gate with: {compose_hint} ; then execute: {exec_hint} . '
        f"Break-glass: set {HOOKS_ENV}='runtime=host' for this invocation."
    )
    raise RuntimeError(message)


# ============================================================================
# Private Helpers
# ============================================================================


def _emit_optional_step_warnings(records: List[Dict[str, object]]) -> None:
    for record in records:
        if bool(record.get('required', True)):
            continue
        raw_exit_code = record.get('exit_code')
        exit_code = (
            raw_exit_code
            if isinstance(raw_exit_code, int) and not isinstance(raw_exit_code, bool)
            else 0
        )
        if exit_code == 0:
            continue
        emit_line(
            'WARN: Optional step failed: {} (exit code {}); continuing.'.format(
                record.get('label', 'unknown step'),
                exit_code,
            )
        )
