"""Tests for internal imports policy helpers."""

import importlib

from di_effect_tooling.repo import internal_imports_policy


def test_defaults_are_loaded():
    assert 'packages' in internal_imports_policy.INTERNAL_IMPORTS_SCAN_ROOTS
    assert (
        'di_effect_core.injector.plan_ops'
        in internal_imports_policy.INTERNAL_IMPORTS_LAYER4_INTERNAL_PREFIXES
    )
    assert (
        'Result'
        in internal_imports_policy.INTERNAL_IMPORTS_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES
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
        assert module.INTERNAL_IMPORTS_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES == {
            'Result',
            'Injector',
        }
    finally:
        monkeypatch.delenv('DI_EFFECT_INTERNAL_IMPORTS_POLICY_PATH', raising=False)
        importlib.reload(module)
