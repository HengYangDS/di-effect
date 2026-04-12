"""Tests for import boundary contract policy helpers."""

import importlib

import di_effect_tooling.repo.import_boundary_contracts_policy as import_boundary_contracts_policy
from tests._toml import write_toml_mapping_text_file


def test_defaults_are_loaded():
    assert 'packages' in import_boundary_contracts_policy.IMPORT_BOUNDARY_SCAN_ROOTS
    assert (
        'di_effect_core.injector.plan_ops'
        in import_boundary_contracts_policy.IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES
    )
    assert (
        'Result'
        in import_boundary_contracts_policy.IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES
    )
    assert (
        import_boundary_contracts_policy.IMPORT_BOUNDARY_CONTRACTS_TARGET_ASSET_KIND == 'Assembly'
    )
    assert (
        import_boundary_contracts_policy.IMPORT_BOUNDARY_CONTRACTS_TARGET_SURFACE_ROLE
        == 'assemblies'
    )
    assert any(
        row.path_prefix == 'tests/' and row.source_scope_id == 'prf:repo-tests'
        for row in import_boundary_contracts_policy.IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS
    )
    assert (
        'di-effect-tooling'
        in import_boundary_contracts_policy.IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX[
            'scripts/'
        ]
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'import_boundary_contracts.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'roots = ["scripts"]',
                'internal_module_exempt_path_prefixes = ["packages/di-effect-core/"]',
                '',
                '[rules]',
                'forbidden_internal_module_prefixes = ["di_effect_core.injector.plan_ops"]',
                'forbidden_core_primitive_class_names = ["Result", "Injector"]',
                '',
                '[contracts]',
                'target_asset_kind = "Assembly"',
                'target_surface_role = "assemblies"',
                '',
                '[[source_scope]]',
                'source_scope_id = "act:demo-scripts"',
                'source_asset_kind = "Action"',
                'source_surface_role = "actions"',
                'path_prefix = "scripts/"',
                'allowed_target_ids = ["pkg:di-effect-tooling"]',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_IMPORT_BOUNDARY_CONTRACTS_PATH', str(policy_path))
    module = importlib.reload(import_boundary_contracts_policy)
    try:
        assert module.IMPORT_BOUNDARY_SCAN_ROOTS == ('scripts',)
        assert module.IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES == (
            'packages/di-effect-core/',
        )
        assert module.IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES == (
            'di_effect_core.injector.plan_ops',
        )
        assert {'Result', 'Injector'} == module.IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES
        assert module.IMPORT_BOUNDARY_ALLOWED_TARGET_IDS_BY_PATH_PREFIX['scripts/'] == (
            'pkg:di-effect-tooling',
        )
        assert module.IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX['scripts/'] == (
            'di-effect-tooling',
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_IMPORT_BOUNDARY_CONTRACTS_PATH', raising=False)
        importlib.reload(module)
