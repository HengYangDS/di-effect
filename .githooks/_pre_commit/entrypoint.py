"""Pre-commit hook orchestration."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence

from _hook.repo.surfaces.settings import load_repo_hook_settings_module

import _pre_commit.runtime.control as pre_commit_control
from _pre_commit.runtime.bootstrap import _build_pre_commit_runtime
from _pre_commit.runtime.bootstrap import _PreCommitEntrypointConfig

# ============================================================================
# Types and Constants
# ============================================================================

_PRE_COMMIT_HOOK_ROOT = Path(__file__).resolve().parents[2]
_DOCKER_GATE_SERVICE = 'gate-dev'
_PRE_COMMIT_FAST_CONFIG_RELATIVE = Path('.pre-commit-fast.yaml')
_SCOPED_PRE_COMMIT_RUNNER_TOOL_ID = 'repo.pre-commit.scoped'
_DEFAULT_ROOT_ARTIFACT_CHECK_TTL_SECONDS = 900.0
_ROOT_ARTIFACT_CHECK_CACHE_RELATIVE = Path(
    'var/tools/autonomous/cache/pre-commit-root-artifacts.ok'
)
_GIT_OPS_GUARD_RELATIVE = Path('var/tools/autonomous/locks/git-ops.lock')
_GIT_OPS_GUARD_TIMEOUT_SECONDS = 300.0
_GIT_OPS_GUARD_STALE_SECONDS = 600.0
_PRE_COMMIT_GOVERNANCE_FACTS_MANIFEST_RELATIVE = Path(
    'var/tools/autonomous/cache/pre-commit-governance-facts.json'
)
_PRE_COMMIT_TIMING_EVENTS_RELATIVE = Path('var/reports/hooks/pre-commit.events.jsonl')
_PRE_COMMIT_TOTAL_BUDGET_SECONDS = 120.0
_PRE_COMMIT_GATE_BUDGET_SECONDS = 40.0
_PRE_COMMIT_ROOT_BUDGET_SECONDS = 20.0
_PRE_COMMIT_HOOK_STAGE_BUDGET_SECONDS = 90.0
_PRE_COMMIT_AUTOFIX_RETRY_LIMIT = 1
_PRE_COMMIT_STAGE_CHUNK_SIZE = 200
_PRE_COMMIT_BUDGET_DEFAULTS = (
    (
        'total',
        _PRE_COMMIT_TOTAL_BUDGET_SECONDS,
        'total',
    ),
    (
        'docker_gate',
        _PRE_COMMIT_GATE_BUDGET_SECONDS,
        'docker_gate',
    ),
    (
        'root_artifact',
        _PRE_COMMIT_ROOT_BUDGET_SECONDS,
        'root_artifact',
    ),
    (
        'hook_stage',
        _PRE_COMMIT_HOOK_STAGE_BUDGET_SECONDS,
        'hook_stage',
    ),
)
_PRE_COMMIT_HEAVY_HOOK_IDS: Sequence[str] = (
    'vale',
    'doc-checks-fast',
    'check-doc-metrics',
    'gitleaks',
    'pydoclint',
    'mypy',
    'ty',
    'format-section-governance',
    'check-section-governance',
    'check-package-data-layout',
    'check-command-literals',
    'check-cross-platform-compat',
    'check-docs-quality-adr-code-links',
    'run-package-metadata-policy',
    'check-format-selection',
    'run-compliance-report',
    'normalize-markdown-eof',
    'normalize-markdown-thematic-breaks',
    'docformatter',
)
hook_settings = load_repo_hook_settings_module('pre_commit')

# ============================================================================
# Public API
# ============================================================================


def run_pre_commit_hook() -> int:
    """Run the private pre-commit entrypoint with canonical local runtime."""
    return pre_commit_control._run_main(
        runtime=_build_pre_commit_runtime(_build_pre_commit_entrypoint_config())
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _pre_commit_profile_forces_root_artifact_check() -> bool:
    """Return whether the pre-commit profile forces root-artifact repair and policy."""
    return str(hook_settings.hook_pre_commit_proof()) == 'full-root'


def _build_pre_commit_entrypoint_config() -> _PreCommitEntrypointConfig:
    """Return the stable entrypoint projection for pre-commit runtime bootstrap."""
    return _PreCommitEntrypointConfig(
        hook_root=_PRE_COMMIT_HOOK_ROOT,
        docker_gate_service=_DOCKER_GATE_SERVICE,
        fast_config_relative=_PRE_COMMIT_FAST_CONFIG_RELATIVE,
        scoped_pre_commit_runner_tool_id=_SCOPED_PRE_COMMIT_RUNNER_TOOL_ID,
        root_artifact_check_ttl_seconds=_DEFAULT_ROOT_ARTIFACT_CHECK_TTL_SECONDS,
        root_artifact_check_cache_relative=_ROOT_ARTIFACT_CHECK_CACHE_RELATIVE,
        git_ops_guard_relative=_GIT_OPS_GUARD_RELATIVE,
        git_ops_guard_timeout_seconds=_GIT_OPS_GUARD_TIMEOUT_SECONDS,
        git_ops_guard_stale_seconds=_GIT_OPS_GUARD_STALE_SECONDS,
        governance_manifest_relative=_PRE_COMMIT_GOVERNANCE_FACTS_MANIFEST_RELATIVE,
        timing_events_relative=_PRE_COMMIT_TIMING_EVENTS_RELATIVE,
        budget_defaults=_PRE_COMMIT_BUDGET_DEFAULTS,
        autofix_retry_limit=_PRE_COMMIT_AUTOFIX_RETRY_LIMIT,
        stage_chunk_size=_PRE_COMMIT_STAGE_CHUNK_SIZE,
        heavy_hook_ids=_PRE_COMMIT_HEAVY_HOOK_IDS,
        force_root_artifact_check=_pre_commit_profile_forces_root_artifact_check,
    )
