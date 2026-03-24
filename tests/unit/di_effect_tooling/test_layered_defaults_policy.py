"""Tests for layered defaults policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from di_effect_tooling.repo import layered_defaults_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert layered_defaults_policy.LAYERED_DEFAULTS_LOADER_MODULE == (
        'di_effect_tooling.repo.policy_loader'
    )
    assert layered_defaults_policy.LAYERED_DEFAULTS_LOADER_FUNCTION == (
        'load_toml_pkgdata_profile_strict'
    )
    assert layered_defaults_policy.LAYERED_DEFAULTS_LOADER_PACKAGE == 'di_effect_tooling'
    assert layered_defaults_policy.LAYERED_DEFAULTS_FORBIDDEN_CONSTANT_PREFIXES == ('DEFAULT_',)
    assert layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_cutover_stage_rollout_profile():
    assert (
        'scripts/maintenance/run_cutover_stage_rollout.py',
        'DI_EFFECT_RUN_CUTOVER_STAGE_ROLLOUT_PROFILE_PATH',
        '.config/tooling/automation/cutover_stage_rollout.toml',
        ('pkgdata', 'profiles', 'automation', 'cutover_stage_rollout.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_capture_rollout_checkpoint_profile():
    assert (
        'scripts/ops/capture_rollout_checkpoint.py',
        'DI_EFFECT_CAPTURE_ROLLOUT_CHECKPOINT_PROFILE_PATH',
        '.config/tooling/automation/capture_rollout_checkpoint.toml',
        ('pkgdata', 'profiles', 'automation', 'capture_rollout_checkpoint.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_run_policy_profile():
    assert (
        'scripts/run/run_policy.py',
        'DI_EFFECT_RUN_POLICY_PROFILE_PATH',
        '.config/tooling/automation/run_policy.toml',
        ('pkgdata', 'profiles', 'automation', 'run_policy.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_run_diff_validation_profile():
    assert (
        'scripts/maintenance/run_diff_validation.py',
        'DI_EFFECT_RUN_DIFF_VALIDATION_PROFILE_PATH',
        '.config/tooling/automation/run_diff_validation.toml',
        ('pkgdata', 'profiles', 'automation', 'run_diff_validation.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_run_autonomy_foundation_rollout_profile():
    assert (
        'scripts/maintenance/run_autonomy_foundation_rollout.py',
        'DI_EFFECT_RUN_AUTONOMY_FOUNDATION_ROLLOUT_PROFILE_PATH',
        '.config/tooling/automation/run_autonomy_foundation_rollout.toml',
        ('pkgdata', 'profiles', 'automation', 'run_autonomy_foundation_rollout.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_run_autonomy_full_rollout_profile():
    assert (
        'scripts/maintenance/run_autonomy_full_rollout.py',
        'DI_EFFECT_RUN_AUTONOMY_FULL_ROLLOUT_PROFILE_PATH',
        '.config/tooling/automation/run_autonomy_full_rollout.toml',
        ('pkgdata', 'profiles', 'automation', 'run_autonomy_full_rollout.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_run_single_agent_orchestrator_profile():
    assert (
        'scripts/maintenance/run_single_agent_orchestrator.py',
        'DI_EFFECT_RUN_SINGLE_AGENT_ORCHESTRATOR_PROFILE_PATH',
        '.config/tooling/automation/run_single_agent_orchestrator.toml',
        ('pkgdata', 'profiles', 'automation', 'run_single_agent_orchestrator.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_maintain_autonomy_memory_profile():
    assert (
        'scripts/maintenance/maintain_autonomy_memory.py',
        'DI_EFFECT_MAINTAIN_AUTONOMY_MEMORY_PROFILE_PATH',
        '.config/tooling/automation/maintain_autonomy_memory.toml',
        ('pkgdata', 'profiles', 'automation', 'maintain_autonomy_memory.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_manage_autonomy_runtime_profile():
    assert (
        'scripts/maintenance/manage_autonomy_runtime.py',
        'DI_EFFECT_MANAGE_AUTONOMY_RUNTIME_PROFILE_PATH',
        '.config/tooling/automation/manage_autonomy_runtime.toml',
        ('pkgdata', 'profiles', 'automation', 'manage_autonomy_runtime.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_manage_temporal_runtime_profile():
    assert (
        'scripts/maintenance/manage_temporal_runtime.py',
        'DI_EFFECT_MANAGE_TEMPORAL_RUNTIME_PROFILE_PATH',
        '.config/tooling/automation/manage_temporal_runtime.toml',
        ('pkgdata', 'profiles', 'automation', 'manage_temporal_runtime.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_manage_temporal_schedules_profile():
    assert (
        'scripts/maintenance/manage_temporal_schedules.py',
        'DI_EFFECT_MANAGE_TEMPORAL_SCHEDULES_PROFILE_PATH',
        '.config/tooling/automation/manage_temporal_schedules.toml',
        ('pkgdata', 'profiles', 'automation', 'manage_temporal_schedules.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_run_temporal_governance_cycle_profile():
    assert (
        'scripts/maintenance/run_temporal_governance_cycle.py',
        'DI_EFFECT_RUN_TEMPORAL_GOVERNANCE_CYCLE_PROFILE_PATH',
        '.config/tooling/automation/run_temporal_governance_cycle.toml',
        ('pkgdata', 'profiles', 'automation', 'run_temporal_governance_cycle.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_generate_temporal_capacity_report_profile():
    assert (
        'scripts/maintenance/generate_temporal_capacity_report.py',
        'DI_EFFECT_GENERATE_TEMPORAL_CAPACITY_REPORT_PROFILE_PATH',
        '.config/tooling/automation/generate_temporal_capacity_report.toml',
        ('pkgdata', 'profiles', 'automation', 'generate_temporal_capacity_report.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_capture_runtime_process_inventory_profile():
    assert (
        'scripts/maintenance/capture_runtime_process_inventory.py',
        'DI_EFFECT_CAPTURE_RUNTIME_PROCESS_INVENTORY_PROFILE_PATH',
        '.config/tooling/automation/capture_runtime_process_inventory.toml',
        ('pkgdata', 'profiles', 'automation', 'capture_runtime_process_inventory.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_prune_autonomy_dangling_images_profile():
    assert (
        'scripts/maintenance/prune_autonomy_dangling_images.py',
        'DI_EFFECT_PRUNE_AUTONOMY_DANGLING_IMAGES_PROFILE_PATH',
        '.config/tooling/automation/prune_autonomy_dangling_images.toml',
        ('pkgdata', 'profiles', 'automation', 'prune_autonomy_dangling_images.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_registry_includes_cleanup_host_runtime_residue_profile():
    assert (
        'scripts/maintenance/cleanup_host_runtime_residue.py',
        'DI_EFFECT_CLEANUP_HOST_RUNTIME_RESIDUE_PROFILE_PATH',
        '.config/tooling/automation/cleanup_host_runtime_residue.toml',
        ('pkgdata', 'profiles', 'automation', 'cleanup_host_runtime_residue.toml'),
    ) in layered_defaults_policy.LAYERED_DEFAULTS_PROFILE_ROWS


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'layered_defaults.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[loader]',
                'module = "tooling.repo.policy_loader"',
                'function = "load_profile"',
                'package = "tooling"',
                '',
                '[forbidden]',
                'script_constant_prefixes = ["DEFAULT_", "LEGACY_"]',
                '',
                '[[profiles]]',
                'script = "scripts/run/demo.py"',
                'env_key = "DEMO_PROFILE_PATH"',
                'repo_profile = ".config/tooling/demo.toml"',
                'pkgdata_rel = ["pkgdata", "profiles", "demo.toml"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    monkeypatch.setenv('DI_EFFECT_LAYERED_DEFAULTS_POLICY_PATH', str(policy_path))
    module = importlib.reload(layered_defaults_policy)
    try:
        assert module.LAYERED_DEFAULTS_LOADER_MODULE == 'tooling.repo.policy_loader'
        assert module.LAYERED_DEFAULTS_LOADER_FUNCTION == 'load_profile'
        assert module.LAYERED_DEFAULTS_LOADER_PACKAGE == 'tooling'
        assert module.LAYERED_DEFAULTS_FORBIDDEN_CONSTANT_PREFIXES == ('DEFAULT_', 'LEGACY_')
        assert module.LAYERED_DEFAULTS_PROFILE_ROWS == (
            (
                'scripts/run/demo.py',
                'DEMO_PROFILE_PATH',
                '.config/tooling/demo.toml',
                ('pkgdata', 'profiles', 'demo.toml'),
            ),
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_LAYERED_DEFAULTS_POLICY_PATH', raising=False)
        importlib.reload(module)
