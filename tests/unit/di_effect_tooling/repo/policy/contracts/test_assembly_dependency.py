"""Tests for assembly dependency contract policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.contracts.dependencies.assembly as module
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
                'source_asset_kind = "Assembly"',
                'source_surface_role = "assemblies"',
                'target_asset_kind = "Assembly"',
                'target_surface_role = "assemblies"',
                '',
                '[[assembly]]',
                'assembly_id = "pkg:di-effect-foundation"',
                'assembly = "di-effect-foundation"',
                'allowed_dependency_ids = []',
                '',
                '[[assembly]]',
                'assembly_id = "pkg:di-effect-core"',
                'assembly = "di-effect-core"',
                'allowed_dependency_ids = ["pkg:di-effect-foundation"]',
            ]
        )
        + '\n'
    )


# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert module.ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_ASSET_KIND == 'Assembly'
    assert module.ASSEMBLY_DEPENDENCY_CONTRACTS_SOURCE_SURFACE_ROLE == 'assemblies'
    assert module.ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_ASSET_KIND == 'Assembly'
    assert module.ASSEMBLY_DEPENDENCY_CONTRACTS_TARGET_SURFACE_ROLE == 'assemblies'
    assert module.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES['di-effect-contracts'] == (
        'di-effect-core',
        'di-effect-foundation',
    )
    assert module.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES['di-effect-core'] == (
        'di-effect-foundation',
    )
    assert set(module.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES['di-effect-cli']) == {
        'di-effect-adapters',
        'di-effect-contracts',
        'di-effect-core',
        'di-effect-foundation',
        'di-effect-stdlib',
        'di-effect-tooling',
    }
    assert set(module.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES['di-effect-tooling']) == {
        'di-effect-adapters',
        'di-effect-contracts',
        'di-effect-core',
        'di-effect-data',
        'di-effect-foundation',
        'di-effect-governance',
        'di-effect-orchestration',
        'di-effect-stdlib',
    }


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'assembly_dependency_contracts.toml'
    write_toml_mapping_text_file(policy_path, _policy_text())

    monkeypatch.setenv('DI_EFFECT_ASSEMBLY_DEPENDENCY_CONTRACTS_PATH', str(policy_path))
    reloaded = importlib.reload(module)
    try:
        assert reloaded.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES == {
            'di-effect-foundation': (),
            'di-effect-core': ('di-effect-foundation',),
        }
    finally:
        monkeypatch.delenv('DI_EFFECT_ASSEMBLY_DEPENDENCY_CONTRACTS_PATH', raising=False)
        importlib.reload(reloaded)


def test_policy_rejects_dependency_cycles(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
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
                'assembly_id = "pkg:di-effect-foundation"',
                'assembly = "di-effect-foundation"',
                'allowed_dependency_ids = ["pkg:di-effect-core"]',
                '',
                '[[assembly]]',
                'assembly_id = "pkg:di-effect-core"',
                'assembly = "di-effect-core"',
                'allowed_dependency_ids = ["pkg:di-effect-foundation"]',
            ]
        )
        + '\n',
    )

    monkeypatch.setenv('DI_EFFECT_ASSEMBLY_DEPENDENCY_CONTRACTS_PATH', str(policy_path))
    try:
        with pytest.raises(
            ValueError,
            match=(
                'assembly dependency cycle detected: '
                '(di-effect-foundation -> di-effect-core -> di-effect-foundation'
                '|di-effect-core -> di-effect-foundation -> di-effect-core)'
            ),
        ):
            reloaded = importlib.reload(module)
            reloaded.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES
    finally:
        monkeypatch.delenv('DI_EFFECT_ASSEMBLY_DEPENDENCY_CONTRACTS_PATH', raising=False)
        importlib.reload(module)
