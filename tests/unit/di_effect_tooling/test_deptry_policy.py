"""Tests for deptry policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.deptry_policy as deptry_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert deptry_policy.DEPTRY_PACKAGE_ROOT == 'packages'
    assert deptry_policy.DEPTRY_SRC_DIR_NAME == 'src'
    assert deptry_policy.DEPTRY_PYPROJECT_FILENAME == 'pyproject.toml'
    assert deptry_policy.DEPTRY_IGNORE_NOTEBOOKS is True
    assert deptry_policy.DEPTRY_ENFORCED_ISSUE_CODES == ('DEP001', 'DEP003', 'DEP004')
    assert deptry_policy.DEPTRY_IGNORE_ISSUE_CODES == ('DEP002', 'DEP005')
    assert '.config/tooling/repo/deptry.toml' in deptry_policy.DEPTRY_GLOBAL_TRIGGER_PATHS
    assert deptry_policy.DEPTRY_PACKAGE_MODULE_NAME_MAP['pyyaml'] == ('yaml',)
    assert deptry_policy.deptry_rule_ignores_for_package('di-effect-tooling') == {
        'DEP001': ('duckdb', 'scripts'),
        'DEP003': ('duckdb', 'scripts'),
    }


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'deptry.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'package_root = "./workspace/packages"',
                'src_dir_name = "lib"',
                'pyproject_filename = "project.toml"',
                'ignore_notebooks = false',
                'enforced_issue_codes = ["DEP001"]',
                'ignore_issue_codes = ["DEP002"]',
                'global_trigger_paths = ["./scripts/run/run_deptry.py"]',
                '',
                '[scan.package_module_name_map]',
                'pyyaml = ["yaml", "yaml_ext"]',
                '',
                '[[package_rule_ignore]]',
                'package = "demo"',
                'rule = "DEP003"',
                'modules = ["legacy_yaml"]',
                'reason = "bounded exception"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_DEPTRY_POLICY_PATH', str(policy_path))
    module = importlib.reload(deptry_policy)
    try:
        assert module.DEPTRY_PACKAGE_ROOT == 'workspace/packages'
        assert module.DEPTRY_SRC_DIR_NAME == 'lib'
        assert module.DEPTRY_PYPROJECT_FILENAME == 'project.toml'
        assert module.DEPTRY_IGNORE_NOTEBOOKS is False
        assert module.DEPTRY_ENFORCED_ISSUE_CODES == ('DEP001',)
        assert module.DEPTRY_IGNORE_ISSUE_CODES == ('DEP002',)
        assert module.DEPTRY_GLOBAL_TRIGGER_PATHS == ('scripts/run/run_deptry.py',)
        assert module.DEPTRY_PACKAGE_MODULE_NAME_MAP['pyyaml'] == ('yaml', 'yaml_ext')
        assert module.DEPTRY_PACKAGE_MODULE_NAME_MAP['async-generator'] == ('async_generator',)
        assert module.deptry_rule_ignores_for_package('demo') == {
            'DEP003': ('legacy_yaml',),
        }
    finally:
        monkeypatch.delenv('DI_EFFECT_DEPTRY_POLICY_PATH', raising=False)
        importlib.reload(module)
