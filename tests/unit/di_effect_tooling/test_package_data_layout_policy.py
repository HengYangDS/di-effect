"""Tests for package data layout policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.package_data_layout_policy as package_data_layout_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert package_data_layout_policy.PACKAGE_DATA_LAYOUT_PACKAGES_ROOT == 'packages'
    assert package_data_layout_policy.PACKAGE_DATA_LAYOUT_PKGDATA_DIR == 'pkgdata'
    assert package_data_layout_policy.PACKAGE_DATA_LAYOUT_DISALLOWED_STORAGE_DIRS


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'package_data_layout.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[layout]',
                'packages_root = "pkg"',
                'pkgdata_dir = "assets_data"',
                'package_typed_marker = "typed.marker"',
                'ignored_dir_names = ["cache"]',
                'disallowed_storage_dirs = ["a", "b"]',
                'python_module_suffixes = [".py"]',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_PACKAGE_DATA_LAYOUT_POLICY_PATH', str(policy_path))
    module = importlib.reload(package_data_layout_policy)
    try:
        assert module.PACKAGE_DATA_LAYOUT_PACKAGES_ROOT == 'pkg'
        assert module.PACKAGE_DATA_LAYOUT_PKGDATA_DIR == 'assets_data'
        assert module.PACKAGE_DATA_LAYOUT_PACKAGE_TYPED_MARKER == 'typed.marker'
        assert module.PACKAGE_DATA_LAYOUT_IGNORED_DIR_NAMES == ('cache',)
        assert module.PACKAGE_DATA_LAYOUT_DISALLOWED_STORAGE_DIRS == ('a', 'b')
        assert module.PACKAGE_DATA_LAYOUT_PY_MODULE_SUFFIXES == ('.py',)
    finally:
        monkeypatch.delenv('DI_EFFECT_PACKAGE_DATA_LAYOUT_POLICY_PATH', raising=False)
        importlib.reload(module)
