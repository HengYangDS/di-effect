"""Tests for config layout policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.config.layout_policy as config_layout_policy
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert 'lint' in config_layout_policy.CONFIG_ALLOWED_DIRS
    assert Path('.config/tooling/repo') == config_layout_policy.TOOLING_REPO_DIR
    assert ('agent_guide_contract.toml', 'agent guide contract policy') in (
        config_layout_policy.TOOLING_REPO_REQUIRED_FILES
    )
    assert ('skill_activation_contracts.toml', 'skill activation contracts') in (
        config_layout_policy.TOOLING_REPO_REQUIRED_FILES
    )
    assert ('changed_scope_guidance.toml', 'changed-scope guidance policy') in (
        config_layout_policy.TOOLING_REPO_REQUIRED_FILES
    )
    assert ('changed_scope_access.toml', 'changed-scope access policy') in (
        config_layout_policy.TOOLING_REPO_REQUIRED_FILES
    )
    assert ('text_boundary_usage.toml', 'text boundary usage policy') in (
        config_layout_policy.TOOLING_REPO_REQUIRED_FILES
    )
    assert ('repo_root_layout.toml', 'repo root layout policy') in (
        config_layout_policy.TOOLING_REPO_REQUIRED_FILES
    )


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'config_layout.toml'
    write_toml_mapping(
        policy_path,
        {
            'config_root': {
                'allowed_dirs': ['cfg'],
                'allowed_files': ['README.md', 'OWNERS'],
            },
            'lint': {
                'allowed_files': ['README.md', 'manifest.toml'],
                'allowed_dirs': ['python'],
                'required_files': ['cfg/lint/a.toml'],
                'forbidden_paths': ['cfg/lint/retired.toml'],
                'subdirs': {
                    'python': {
                        'allowed_files': ['README.md', 'flake8.ini'],
                    }
                },
            },
            'agent_automation': {'allowed_suffixes': ['.toml', '.json']},
            'tooling_repo': {
                'directory': './config/repo',
                'required': [
                    {
                        'path': 'a.toml',
                        'label': 'policy a',
                    }
                ],
            },
        },
    )

    monkeypatch.setenv('DI_EFFECT_CONFIG_LAYOUT_POLICY_PATH', str(policy_path))
    module = importlib.reload(config_layout_policy)
    try:
        assert module.CONFIG_ALLOWED_DIRS == ('cfg',)
        assert module.CONFIG_ALLOWED_FILES == ('README.md', 'OWNERS')
        assert module.LINT_ALLOWED_FILES == ('README.md', 'manifest.toml')
        assert module.LINT_ALLOWED_DIRS == ('python',)
        assert module.LINT_REQUIRED_FILES == ('cfg/lint/a.toml',)
        assert module.LINT_FORBIDDEN_PATHS == ('cfg/lint/retired.toml',)
        assert module.LINT_ALLOWED_SUBDIR_FILES['python'] == ('README.md', 'flake8.ini')
        assert module.AGENT_AUTOMATION_ALLOWED_SUFFIXES == ('.toml', '.json')
        assert Path('config/repo') == module.TOOLING_REPO_DIR
        assert module.TOOLING_REPO_REQUIRED_FILES == (('a.toml', 'policy a'),)
    finally:
        monkeypatch.delenv('DI_EFFECT_CONFIG_LAYOUT_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_tooling_config_tree_uses_toml_except_explicit_json_templates() -> None:
    root = repository_root()
    json_files = sorted(
        path.relative_to(root).as_posix() for path in (root / '.config' / 'tooling').rglob('*.json')
    )
    assert json_files == ['.config/tooling/control_plane/team/role-matrix.template.json']
