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
