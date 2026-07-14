"""Tests for config layout policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest
import yaml

import di_effect_tooling.repo.config.layout_policy as config_layout_policy
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.repo.policy.checks.surfaces.layout.config import collect_config_layout_issues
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
    assert config_layout_policy.CI_ALLOWED_FILES == ('README.md',)
    assert config_layout_policy.CI_ALLOWED_DIRS == (
        'emulators',
        'policies',
        'scripts',
        'templates',
    )
    assert '.config/ci/scripts/install_python_dependencies.sh' in (
        config_layout_policy.CI_REQUIRED_FILES
    )
    assert '.config/ci/install_python_dependencies.sh' in (config_layout_policy.CI_FORBIDDEN_PATHS)
    assert '.config/lint/python/flake8.ini' in config_layout_policy.LINT_FORBIDDEN_PATHS
    assert '.config/lint/python/.flake8' in config_layout_policy.LINT_FORBIDDEN_PATHS
    assert '.config/lint/python/flake8.cfg' in config_layout_policy.LINT_FORBIDDEN_PATHS
    assert '.config/lint/python/flake8.toml' in config_layout_policy.LINT_FORBIDDEN_PATHS
    assert '.config/lint/python/setup.cfg' in config_layout_policy.LINT_FORBIDDEN_PATHS
    assert config_layout_policy.CI_ALLOWED_SUBDIR_FILES['scripts'] == (
        'check_python_runtime.sh',
        'download_file.sh',
        'ensure_policy_cache_surfaces.sh',
        'install_ci_binary_tool.sh',
        'install_mermaid_browser.sh',
        'install_node_from_nodesource.sh',
        'install_python_dependencies.sh',
        'install_shellcheck.sh',
        'install_system_packages.sh',
        'run_optional_pydantic_smoke.sh',
    )
    assert config_layout_policy.CI_ALLOWED_SUBDIR_DIRS['templates'] == ('hosted', 'project')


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
                        'allowed_files': ['README.md', 'ruff-strict.toml'],
                    }
                },
            },
            'agent_automation': {'allowed_suffixes': ['.toml', '.json']},
            'ci': {
                'allowed_files': ['README.md'],
                'allowed_dirs': ['scripts'],
                'required_files': ['cfg/ci/scripts/bootstrap.sh'],
                'forbidden_paths': ['cfg/ci/bootstrap.sh'],
                'subdirs': {
                    'scripts': {
                        'allowed_files': ['bootstrap.sh'],
                    },
                },
            },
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
        assert module.LINT_ALLOWED_SUBDIR_FILES['python'] == ('README.md', 'ruff-strict.toml')
        assert module.CI_ALLOWED_FILES == ('README.md',)
        assert module.CI_ALLOWED_DIRS == ('scripts',)
        assert module.CI_REQUIRED_FILES == ('cfg/ci/scripts/bootstrap.sh',)
        assert module.CI_FORBIDDEN_PATHS == ('cfg/ci/bootstrap.sh',)
        assert module.CI_ALLOWED_SUBDIR_FILES['scripts'] == ('bootstrap.sh',)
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


def test_config_layout_check_enforces_ci_role_directories() -> None:
    assert collect_config_layout_issues(repository_root()) == []


def test_pre_commit_lanes_frontload_config_layout_for_config_changes() -> None:
    root = repository_root()
    for rel_path in ('.pre-commit-fast.yaml', '.pre-commit-config.yaml'):
        payload = yaml.safe_load((root / rel_path).read_text(encoding='utf-8'))
        hooks = {
            hook['id']: hook
            for repo in payload['repos']
            if repo.get('repo') == 'local'
            for hook in repo.get('hooks', [])
        }

        hook = hooks['repo.check.config.layout']

        assert hook['name'] == 'Check config layout'
        assert hook['entry'] == 'di-effect repo check config layout'
        assert hook['pass_filenames'] is False
        assert hook['files'] == r'^\.config/'


def test_fast_pre_commit_execution_boundary_selector_matches_full_lane() -> None:
    root = repository_root()
    full_hooks = _local_pre_commit_hooks(root / '.pre-commit-config.yaml')
    fast_hooks = _local_pre_commit_hooks(root / '.pre-commit-fast.yaml')

    full_hook = full_hooks['check-execution-boundary']
    fast_hook = fast_hooks['check-execution-boundary']

    assert fast_hook['entry'] == full_hook['entry']
    assert fast_hook['pass_filenames'] == full_hook['pass_filenames']
    assert fast_hook['files'] == full_hook['files']


def test_strict_vale_changed_uses_single_canonical_scope_invocation() -> None:
    root = repository_root()

    for rel_path in ('.pre-commit-config.yaml', '.pre-commit-fast.yaml'):
        hooks = _local_pre_commit_hooks(root / rel_path)
        hook = hooks['strict-vale-changed']

        assert hook['name'] == 'Strict prose lint (canonical scope)'
        assert hook['entry'] == 'di-effect repo check quality strict-audits --mode vale --no-cache'
        assert hook['require_serial'] is True
        assert hook['pass_filenames'] is False
        assert hook['files'] == r'^((docs|rules|examples|openspec/changes)/.*\.md|README\.md)$'


def _local_pre_commit_hooks(path: Path) -> dict[str, dict]:
    payload = yaml.safe_load(path.read_text(encoding='utf-8'))
    return {
        hook['id']: hook
        for repo in payload['repos']
        if repo.get('repo') == 'local'
        for hook in repo.get('hooks', [])
    }
