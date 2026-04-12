"""Tests for assembly dependency contract policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import pytest

import di_effect_tooling.repo.assembly_dependency_contracts_policy as module
from tests._toml import write_toml_mapping_text_file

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
                'source_asset_kind = "Assembly"',
                'source_surface_role = "assemblies"',
                'target_asset_kind = "Assembly"',
                'target_surface_role = "assemblies"',
                '',
                '[[assembly]]',
                'assembly_id = "pkg:di-effect-compat"',
                'assembly = "di-effect-compat"',
                'allowed_dependency_ids = []',
                '',
                '[[assembly]]',
                'assembly_id = "pkg:di-effect-core"',
                'assembly = "di-effect-core"',
                'allowed_dependency_ids = ["pkg:di-effect-compat"]',
            ]
        )
        + '\n'
    )


# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert module.ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_ASSET_KIND == 'Assembly'
    assert module.ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_SURFACE_ROLE == 'assemblies'
    assert module.ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_ASSET_KIND == 'Assembly'
    assert module.ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_SURFACE_ROLE == 'assemblies'
    assert module.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES['di-effect-contracts'] == (
        'di-effect-compat',
    )
    assert module.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES['di-effect-core'] == (
        'di-effect-compat',
    )
    assert module.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES['di-effect-cli'] == (
        'di-effect-compat',
        'di-effect-contracts',
        'di-effect-core',
        'di-effect-stdlib',
        'di-effect-tooling',
    )
    assert module.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES['di-effect-tooling'] == (
        'di-effect-compat',
        'di-effect-contracts',
        'di-effect-core',
        'di-effect-stdlib',
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'assembly_dependency_contracts.toml'
    write_toml_mapping_text_file(policy_path, _policy_text())

    monkeypatch.setenv('DI_EFFECT_ASSEMBLY_DEPENDENCY_CONTRACTS_PATH', str(policy_path))
    reloaded = importlib.reload(module)
    try:
        assert reloaded.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES == {
            'di-effect-compat': (),
            'di-effect-core': ('di-effect-compat',),
        }
    finally:
        monkeypatch.delenv('DI_EFFECT_ASSEMBLY_DEPENDENCY_CONTRACTS_PATH', raising=False)
        importlib.reload(reloaded)


def test_policy_rejects_dependency_cycles(monkeypatch, tmp_path):
    policy_path = tmp_path / 'assembly_dependency_contracts.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                '',
                '[contracts]',
                'source_asset_kind = "Assembly"',
                'source_surface_role = "assemblies"',
                'target_asset_kind = "Assembly"',
                'target_surface_role = "assemblies"',
                '',
                '[[assembly]]',
                'assembly_id = "pkg:di-effect-compat"',
                'assembly = "di-effect-compat"',
                'allowed_dependency_ids = ["pkg:di-effect-core"]',
                '',
                '[[assembly]]',
                'assembly_id = "pkg:di-effect-core"',
                'assembly = "di-effect-core"',
                'allowed_dependency_ids = ["pkg:di-effect-compat"]',
            ]
        )
        + '\n',
    )

    monkeypatch.setenv('DI_EFFECT_ASSEMBLY_DEPENDENCY_CONTRACTS_PATH', str(policy_path))
    try:
        with pytest.raises(
            ValueError,
            match='assembly dependency cycle detected: di-effect-compat -> di-effect-core -> di-effect-compat',
        ):
            importlib.reload(module)
    finally:
        monkeypatch.delenv('DI_EFFECT_ASSEMBLY_DEPENDENCY_CONTRACTS_PATH', raising=False)
        importlib.reload(module)
