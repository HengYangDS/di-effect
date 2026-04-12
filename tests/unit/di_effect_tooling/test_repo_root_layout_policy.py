"""Tests for repo-root layout policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.repo_root_layout_policy as repo_root_layout_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert 'docs' in repo_root_layout_policy.REPO_ROOT_ALLOWED_DIRS
    assert 'README.md' in repo_root_layout_policy.REPO_ROOT_ALLOWED_FILES


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'repo_root_layout.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[repo_root]',
                'allowed_dirs = ["workspace", "./state"]',
                'allowed_files = ["README.md", "./NOTICE"]',
            ]
        )
        + '\n',
    )

    monkeypatch.setenv('DI_EFFECT_REPO_ROOT_LAYOUT_POLICY_PATH', str(policy_path))
    module = importlib.reload(repo_root_layout_policy)
    try:
        assert module.REPO_ROOT_ALLOWED_DIRS == ('workspace', 'state')
        assert module.REPO_ROOT_ALLOWED_FILES == ('README.md', 'NOTICE')
    finally:
        monkeypatch.delenv('DI_EFFECT_REPO_ROOT_LAYOUT_POLICY_PATH', raising=False)
        importlib.reload(module)
