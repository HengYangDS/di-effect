"""Tests for internal imports policy helpers."""

import importlib

from di_effect_tooling.repo import internal_imports_policy


def test_defaults_are_loaded():
    assert 'packages' in internal_imports_policy.INTERNAL_IMPORTS_SCAN_ROOTS
    assert (
        'di_effect_core.injector.plan_ops'
        in internal_imports_policy.INTERNAL_IMPORTS_LAYER4_INTERNAL_PREFIXES
    )
    assert 'Result' in internal_imports_policy.INTERNAL_IMPORTS_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES
    assert internal_imports_policy.INTERNAL_IMPORTS_LAYER_MATRIX_ENABLED is True
    assert internal_imports_policy.INTERNAL_IMPORTS_PACKAGE_LAYERS['di-effect-core'] == 'foundation'
    assert internal_imports_policy.INTERNAL_IMPORTS_PATH_LAYERS['tests/'] == 'tests'
    assert 'tooling' in internal_imports_policy.INTERNAL_IMPORTS_ALLOWED_LAYER_IMPORTS['tier2']
    assert (
        'di-effect-tooling'
        in internal_imports_policy.INTERNAL_IMPORTS_PATH_ALLOWED_PACKAGES['scripts/']
    )
    assert (
        'di-effect-core' in internal_imports_policy.INTERNAL_IMPORTS_PATH_ALLOWED_PACKAGES['tests/']
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'internal_imports.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[scan]',
                'roots = ["packages", "scripts"]',
                'layering_exempt_path_prefixes = ["packages/di-effect-core/"]',
                '',
                '[rules]',
                'layer4_internal_prefixes = ["di_effect_core.injector.plan_ops"]',
                'forbidden_core_primitive_class_names = ["Result", "Injector"]',
                '',
                '[layers]',
                'enabled = true',
                '',
                '[[layers.package_layers]]',
                'package = "di-effect-core"',
                'layer = "foundation"',
                '',
                '[[layers.path_layers]]',
                'path_prefix = "tests/"',
                'layer = "tests"',
                '',
                '[[layers.allowed_layer_imports]]',
                'source_layer = "tests"',
                'target_layers = ["foundation"]',
                '',
                '[[layers.path_allowed_packages]]',
                'path_prefix = "scripts/"',
                'packages = ["di-effect-tooling"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_INTERNAL_IMPORTS_POLICY_PATH', str(policy_path))
    module = importlib.reload(internal_imports_policy)
    try:
        assert module.INTERNAL_IMPORTS_SCAN_ROOTS == ('packages', 'scripts')
        assert module.INTERNAL_IMPORTS_LAYERING_ALLOWED_PATH_PREFIXES == (
            'packages/di-effect-core/',
        )
        assert module.INTERNAL_IMPORTS_LAYER4_INTERNAL_PREFIXES == (
            'di_effect_core.injector.plan_ops',
        )
        assert {
            'Result',
            'Injector',
        } == module.INTERNAL_IMPORTS_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES
        assert module.INTERNAL_IMPORTS_LAYER_MATRIX_ENABLED is True
        assert module.INTERNAL_IMPORTS_PACKAGE_LAYERS['di-effect-core'] == 'foundation'
        assert module.INTERNAL_IMPORTS_PATH_LAYERS['tests/'] == 'tests'
        assert module.INTERNAL_IMPORTS_ALLOWED_LAYER_IMPORTS['tests'] == ('foundation',)
        assert module.INTERNAL_IMPORTS_PATH_ALLOWED_PACKAGES['scripts/'] == ('di-effect-tooling',)
    finally:
        monkeypatch.delenv('DI_EFFECT_INTERNAL_IMPORTS_POLICY_PATH', raising=False)
        importlib.reload(module)
