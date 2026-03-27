"""Tests for assembly dependency contract policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.assembly_dependency_contracts_policy as module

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
                '[rules]',
                'core_forbidden_external_dependencies = ["attrs", "pyrsistent"]',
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
    assert module.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES['di-effect-core'] == (
        'di-effect-compat',
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'assembly_dependency_contracts.toml'
    policy_path.write_text(_policy_text(), encoding='utf-8')

    monkeypatch.setenv('DI_EFFECT_ASSEMBLY_DEPENDENCY_CONTRACTS_PATH', str(policy_path))
    reloaded = importlib.reload(module)
    try:
        assert reloaded.ASSEMBLY_DEPENDENCY_CONTRACTS_CORE_FORBIDDEN_EXTERNAL_DEPS == (
            'attrs',
            'pyrsistent',
        )
        assert reloaded.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES == {
            'di-effect-compat': (),
            'di-effect-core': ('di-effect-compat',),
        }
    finally:
        monkeypatch.delenv('DI_EFFECT_ASSEMBLY_DEPENDENCY_CONTRACTS_PATH', raising=False)
        monkeypatch.delenv('DI_EFFECT_TIER_DEPENDENCIES_POLICY_PATH', raising=False)
        importlib.reload(reloaded)


def test_policy_accepts_legacy_env_override(monkeypatch, tmp_path):
    policy_path = tmp_path / 'assembly_dependency_contracts.toml'
    policy_path.write_text(_policy_text(), encoding='utf-8')

    monkeypatch.setenv('DI_EFFECT_TIER_DEPENDENCIES_POLICY_PATH', str(policy_path))
    reloaded = importlib.reload(module)
    try:
        assert reloaded.ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES['di-effect-core'] == (
            'di-effect-compat',
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_TIER_DEPENDENCIES_POLICY_PATH', raising=False)
        monkeypatch.delenv('DI_EFFECT_ASSEMBLY_DEPENDENCY_CONTRACTS_PATH', raising=False)
        importlib.reload(reloaded)
