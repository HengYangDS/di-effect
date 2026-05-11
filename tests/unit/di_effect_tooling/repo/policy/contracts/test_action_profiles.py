"""Tests for action profile contract policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.contracts.action_profiles as module
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Private Helpers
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
                'package = "tooling"',
                '',
                '[[action]]',
                'action_id = "act:run_demo"',
                'surface = "command:repo.demo"',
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


def test_defaults_are_loaded() -> None:
    assert module.ACTION_PROFILE_CONTRACTS_ACTION_ASSET_KIND == 'Action'
    assert module.ACTION_PROFILE_CONTRACTS_ACTION_SURFACE_ROLE == 'actions'
    assert module.ACTION_PROFILE_CONTRACTS_PROFILE_ASSET_KIND == 'Policy'
    assert module.ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE == 'di_effect_tooling'
    assert module.ACTION_PROFILE_CONTRACT_ROWS


def test_registry_includes_run_policy_profile() -> None:
    rows = {row.action_id: row for row in module.ACTION_PROFILE_CONTRACT_ROWS}
    assert rows['act:run_policy'].surface == 'command:policy.run'
    assert rows['act:run_policy'].env_key == 'DI_EFFECT_RUN_POLICY_PROFILE_PATH'


def test_registry_includes_package_owned_action_surface() -> None:
    rows = {row.action_id: row for row in module.ACTION_PROFILE_CONTRACT_ROWS}
    assert rows['act:run_daily_snapshots'].surface == 'command:repo.workflow.daily-snapshot'


def test_registry_contains_only_active_action_surfaces() -> None:
    rows = {row.action_id: row for row in module.ACTION_PROFILE_CONTRACT_ROWS}
    assert set(rows) == {
        'act:run_daily_snapshots',
        'act:run_problem_triggered_acceptance',
        'act:run_policy',
    }
    assert rows['act:run_problem_triggered_acceptance'].repo_profile == (
        '.config/tooling/automation/problem_triggered_acceptance.toml'
    )


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'action_profile_contracts.toml'
    write_toml_mapping_text_file(policy_path, _policy_text())

    monkeypatch.setenv('DI_EFFECT_ACTION_PROFILE_CONTRACTS_PATH', str(policy_path))
    reloaded = importlib.reload(module)
    try:
        assert reloaded.ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE == 'tooling'
        assert reloaded.ACTION_PROFILE_CONTRACT_ROWS[0].surface == 'command:repo.demo'
    finally:
        monkeypatch.delenv('DI_EFFECT_ACTION_PROFILE_CONTRACTS_PATH', raising=False)
        importlib.reload(reloaded)
