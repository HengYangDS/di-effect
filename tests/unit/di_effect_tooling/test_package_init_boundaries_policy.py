"""Tests for package init boundary policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.package_init_boundaries_policy as package_init_boundaries_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert package_init_boundaries_policy.PACKAGE_INIT_BOUNDARIES_EXEMPT_PATHS == (
        'packages/di-effect-core/src/di_effect_core/injector/__init__.py',
        'packages/di-effect-core/src/di_effect_core/result/__init__.py',
        'packages/di-effect-core/src/di_effect_core/runtime/invocation/__init__.py',
    )
    assert (
        package_init_boundaries_policy.PACKAGE_INIT_BOUNDARIES_FORBID_SAME_PACKAGE_IMPORTS is True
    )
    assert package_init_boundaries_policy.PACKAGE_INIT_BOUNDARIES_FORBID_PUBLIC_DEFINITIONS is True
    assert package_init_boundaries_policy.PACKAGE_INIT_BOUNDARIES_FORBID_MODULE_GETATTR is True
    assert package_init_boundaries_policy.PACKAGE_INIT_BOUNDARIES_FORBID_NONEMPTY_ALL is True


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'package_init_boundaries.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'exempt_paths = ["packages/*/src/pkg_demo/__init__.py"]',
                '',
                '[rules]',
                'forbid_same_package_imports = false',
                'forbid_public_definitions = true',
                'forbid_module_getattr = false',
                'forbid_nonempty_all = false',
                '',
            ]
        ),
    )
    monkeypatch.setenv('DI_EFFECT_PACKAGE_INIT_BOUNDARIES_POLICY_PATH', str(policy_path))
    module = importlib.reload(package_init_boundaries_policy)
    try:
        assert module.PACKAGE_INIT_BOUNDARIES_EXEMPT_PATHS == (
            'packages/*/src/pkg_demo/__init__.py',
        )
        assert module.PACKAGE_INIT_BOUNDARIES_FORBID_SAME_PACKAGE_IMPORTS is False
        assert module.PACKAGE_INIT_BOUNDARIES_FORBID_PUBLIC_DEFINITIONS is True
        assert module.PACKAGE_INIT_BOUNDARIES_FORBID_MODULE_GETATTR is False
        assert module.PACKAGE_INIT_BOUNDARIES_FORBID_NONEMPTY_ALL is False
    finally:
        monkeypatch.delenv('DI_EFFECT_PACKAGE_INIT_BOUNDARIES_POLICY_PATH', raising=False)
        importlib.reload(module)
