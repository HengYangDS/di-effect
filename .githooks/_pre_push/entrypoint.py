"""Pre-push hook orchestration."""

# ============================================================================
# Imports
# ============================================================================

import time
from pathlib import Path

import _hook.repo.loading as repo_loading
from _hook.repo.surfaces.settings import load_repo_hook_settings_module

import _pre_push.runtime.control as pre_push_control
from _pre_push.runtime.bootstrap import _build_pre_push_runtime
from _pre_push.runtime.bootstrap import _PrePushEntrypointConfig

# ============================================================================
# Types and Constants
# ============================================================================

_DOCKER_GATE_SERVICE = 'gate-dev'
_DOCKER_SHADOW_EXEC_MODULE = 'di_effect_tooling.repo.autonomy.runtime.docker.shadow'
_PRE_PUSH_GUARD_RELATIVE = Path('var/tools/autonomy/locks/pre-push.lock')
_GIT_OPS_GUARD_RELATIVE = Path('var/tools/autonomy/locks/git-ops.lock')
_GIT_OPS_GUARD_TIMEOUT_SECONDS = 300.0
_GIT_OPS_GUARD_STALE_SECONDS = 600.0
_PRE_PUSH_INDEX_LOCK_STALE_SECONDS = 120.0
_PRE_PUSH_GOVERNANCE_FACTS_MANIFEST_RELATIVE = Path(
    'var/tools/autonomy/cache/pre-push-governance-facts.json'
)
_PRE_PUSH_TIMING_EVENTS_RELATIVE = Path('var/reports/hooks/pre-push.events.jsonl')
_PRE_PUSH_TOTAL_BUDGET_SECONDS = 180.0
_PRE_PUSH_GATE_BUDGET_SECONDS = 45.0
_PRE_PUSH_SERIAL_BUDGET_SECONDS = 120.0
_PRE_PUSH_POLICY_FULL_BUDGET_SECONDS = 150.0
_PRE_PUSH_TEMPLATE_BUDGET_SECONDS = 60.0
_PRE_PUSH_BUDGET_DEFAULTS = (
    ('total', _PRE_PUSH_TOTAL_BUDGET_SECONDS, 'total'),
    ('docker_gate', _PRE_PUSH_GATE_BUDGET_SECONDS, 'docker_gate'),
    ('serial_steps', _PRE_PUSH_SERIAL_BUDGET_SECONDS, 'serial_steps'),
    ('policy_full', _PRE_PUSH_POLICY_FULL_BUDGET_SECONDS, 'policy_full'),
    ('template_steps', _PRE_PUSH_TEMPLATE_BUDGET_SECONDS, 'template_steps'),
)
_PARALLEL_TEMPLATE_WORKER_CAP = 2
_ZERO_GIT_SHA = '0' * 40
_PUSH_STDIN_REF_FIELD_COUNT = 4
_CI_TEMPLATE_SCOPE_PREFIXES: tuple[str, ...] = (
    '.config/ci/',
    '.github/workflows/',
    '.gitlab/',
)
_CI_TEMPLATE_SCOPE_PATHS: set[str] = {
    '.gitlab-ci.yml',
    '.config/tooling/repo/execution_boundary.toml',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/config/automation/ci_template_consistency.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/ci/cli/templates.py',
    ('packages/di-effect-tooling/src/di_effect_tooling/repo/ci_template_consistency_policy.py'),
}
hook_hints = load_repo_hook_settings_module('hints')
hook_settings = load_repo_hook_settings_module('pre_push')
_PRE_PUSH_SKIP_MESSAGE = f'pre-push skipped via {hook_hints.hook_hint("push", "skip")}\n'

# ============================================================================
# Public API
# ============================================================================


def run_pre_push_hook() -> int:
    """Run the private pre-push entrypoint with canonical local runtime."""
    profile = _pre_push_profile()
    return pre_push_control._run_main(
        runtime=_build_pre_push_runtime(_build_pre_push_entrypoint_config()),
        started_total=time.monotonic(),
        strict_mode=profile == 'strict',
        run_hardening=profile in {'hardened', 'strict'},
        skip_requested=hook_settings.hook_pre_push_skip_requested(),
        skip_message=_PRE_PUSH_SKIP_MESSAGE,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _pre_push_profile() -> str:
    """Return the canonical pre-push proof profile."""
    return str(hook_settings.hook_pre_push_proof())


def _pre_push_branch_policy_bypassed() -> bool:
    """Return whether only restricted branch publication policy should be bypassed."""
    return bool(hook_settings.hook_pre_push_branch_bypassed())


def _build_pre_push_entrypoint_config() -> _PrePushEntrypointConfig:
    """Return the stable entrypoint projection for pre-push runtime bootstrap."""
    return _PrePushEntrypointConfig(
        hook_root=repo_loading.REPO_ROOT,
        docker_gate_service=_DOCKER_GATE_SERVICE,
        docker_shadow_exec_module=_DOCKER_SHADOW_EXEC_MODULE,
        pre_push_guard_relative=_PRE_PUSH_GUARD_RELATIVE,
        git_ops_guard_relative=_GIT_OPS_GUARD_RELATIVE,
        git_ops_guard_timeout_seconds=_GIT_OPS_GUARD_TIMEOUT_SECONDS,
        git_ops_guard_stale_seconds=_GIT_OPS_GUARD_STALE_SECONDS,
        pre_push_index_lock_stale_seconds=_PRE_PUSH_INDEX_LOCK_STALE_SECONDS,
        governance_manifest_relative=_PRE_PUSH_GOVERNANCE_FACTS_MANIFEST_RELATIVE,
        timing_events_relative=_PRE_PUSH_TIMING_EVENTS_RELATIVE,
        budget_defaults=_PRE_PUSH_BUDGET_DEFAULTS,
        parallel_template_worker_cap=_PARALLEL_TEMPLATE_WORKER_CAP,
        zero_git_sha=_ZERO_GIT_SHA,
        push_stdin_ref_field_count=_PUSH_STDIN_REF_FIELD_COUNT,
        ci_template_scope_prefixes=_CI_TEMPLATE_SCOPE_PREFIXES,
        ci_template_scope_paths=_CI_TEMPLATE_SCOPE_PATHS,
        branch_policy_bypassed=_pre_push_branch_policy_bypassed,
    )
