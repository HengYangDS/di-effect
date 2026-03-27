"""Tests for action profile contract policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.action_profile_contracts_policy as module

# ============================================================================
# Helpers
# ============================================================================


def _policy_text() -> str:
    return (
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                '',
                '[contracts]',
                'action_asset_kind = "Action"',
                'action_surface_role = "actions"',
                'profile_asset_kind = "Policy"',
                '',
                '[loader]',
                'module = "tooling.repo.policy_loader"',
                'function = "load_profile"',
                'package = "tooling"',
                '',
                '[forbidden]',
                'script_constant_prefixes = ["DEFAULT_", "LEGACY_"]',
                '',
                '[[action]]',
                'action_id = "act:run_demo"',
                'script = "scripts/run/demo.py"',
                'env_key = "DEMO_PROFILE_PATH"',
                'repo_profile = ".config/tooling/demo.toml"',
                'pkgdata_rel = ["pkgdata", "profiles", "demo.toml"]',
            ]
        )
        + '\n'
    )


# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert module.ACTION_PROFILE_CONTRACTS_ACTION_ASSET_KIND == 'Action'
    assert module.ACTION_PROFILE_CONTRACTS_ACTION_SURFACE_ROLE == 'actions'
    assert module.ACTION_PROFILE_CONTRACTS_PROFILE_ASSET_KIND == 'Policy'
    assert module.ACTION_PROFILE_CONTRACTS_LOADER_MODULE == 'di_effect_tooling.repo.policy_loader'
    assert module.ACTION_PROFILE_CONTRACTS_LOADER_FUNCTION == 'load_toml_pkgdata_profile_strict'
    assert module.ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE == 'di_effect_tooling'
    assert module.ACTION_PROFILE_CONTRACTS_FORBIDDEN_CONSTANT_PREFIXES == ('DEFAULT_',)
    assert module.ACTION_PROFILE_CONTRACT_ROWS


def test_registry_includes_run_policy_profile():
    rows = {row.action_id: row for row in module.ACTION_PROFILE_CONTRACT_ROWS}
    assert rows['act:run_policy'].script == 'scripts/run/run_policy.py'
    assert rows['act:run_policy'].env_key == 'DI_EFFECT_RUN_POLICY_PROFILE_PATH'


def test_registry_includes_cutover_stage_rollout_profile():
    rows = {row.action_id: row for row in module.ACTION_PROFILE_CONTRACT_ROWS}
    assert rows['act:run_cutover_stage_rollout'].repo_profile == (
        '.config/tooling/automation/cutover_stage_rollout.toml'
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'action_profile_contracts.toml'
    policy_path.write_text(_policy_text(), encoding='utf-8')

    monkeypatch.setenv('DI_EFFECT_ACTION_PROFILE_CONTRACTS_PATH', str(policy_path))
    reloaded = importlib.reload(module)
    try:
        assert reloaded.ACTION_PROFILE_CONTRACTS_LOADER_MODULE == 'tooling.repo.policy_loader'
        assert reloaded.ACTION_PROFILE_CONTRACTS_LOADER_FUNCTION == 'load_profile'
        assert reloaded.ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE == 'tooling'
        assert reloaded.ACTION_PROFILE_CONTRACTS_FORBIDDEN_CONSTANT_PREFIXES == (
            'DEFAULT_',
            'LEGACY_',
        )
        assert reloaded.ACTION_PROFILE_CONTRACT_ROWS[0].script == 'scripts/run/demo.py'
    finally:
        monkeypatch.delenv('DI_EFFECT_ACTION_PROFILE_CONTRACTS_PATH', raising=False)
        monkeypatch.delenv('DI_EFFECT_LAYERED_DEFAULTS_POLICY_PATH', raising=False)
        importlib.reload(reloaded)


def test_policy_accepts_legacy_env_override(monkeypatch, tmp_path):
    policy_path = tmp_path / 'action_profile_contracts.toml'
    policy_path.write_text(_policy_text(), encoding='utf-8')

    monkeypatch.setenv('DI_EFFECT_LAYERED_DEFAULTS_POLICY_PATH', str(policy_path))
    reloaded = importlib.reload(module)
    try:
        assert reloaded.ACTION_PROFILE_CONTRACT_ROWS[0].env_key == 'DEMO_PROFILE_PATH'
    finally:
        monkeypatch.delenv('DI_EFFECT_LAYERED_DEFAULTS_POLICY_PATH', raising=False)
        monkeypatch.delenv('DI_EFFECT_ACTION_PROFILE_CONTRACTS_PATH', raising=False)
        importlib.reload(reloaded)
