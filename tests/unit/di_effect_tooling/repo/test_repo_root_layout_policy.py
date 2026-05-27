"""Tests for repo-root layout policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.artifacts.root.layout as repo_root_layout_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert 'docs' in repo_root_layout_policy.REPO_ROOT_ALLOWED_DIRS
    assert 'di-effect' in repo_root_layout_policy.REPO_ROOT_ALLOWED_FILES
    assert 'README.md' in repo_root_layout_policy.REPO_ROOT_ALLOWED_FILES
    assert 'CHANGELOG.md' in repo_root_layout_policy.REPO_ROOT_ALLOWED_FILES
    assert 'CONTRIBUTING.md' in repo_root_layout_policy.REPO_ROOT_ALLOWED_FILES
    assert 'packages/README.md' in repo_root_layout_policy.REPO_ROOT_REQUIRED_ENTRYPOINT_READMES
    assert repo_root_layout_policy.REPO_ROOT_REQUIRED_PROJECT_SURFACE_FILES == (
        'README.md',
        'LICENSE',
        '.gitlab-ci.yml',
        'CHANGELOG.md',
        'CONTRIBUTING.md',
    )
    assert repo_root_layout_policy.REPO_ROOT_ENTRY_GROUPS['var'] == 'runtime_and_proof_surfaces'
    assert (
        repo_root_layout_policy.REPO_ROOT_ENTRY_GROUPS['di-effect'] == 'repo_identity_and_bootstrap'
    )
    assert repo_root_layout_policy.REPO_ROOT_LOCAL_RUNTIME_EXCEPTION_DIRS == ('.pixi',)
    assert repo_root_layout_policy.REPO_ROOT_LOCAL_HOST_STATE_DIRS == (
        '.idea',
        '.vscode',
        '.history',
        '.ai',
        '.junie',
        '.claude',
        '.codex',
    )
    assert repo_root_layout_policy.REPO_ROOT_GROUP_SUMMARIES['governed_source_surfaces'].startswith(
        'Long-lived tracked source trees.'
    )


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'repo_root_layout.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[repo_root]',
                'allowed_dirs = ["workspace", "./state"]',
                'allowed_files = ["README.md", "./NOTICE", "./di-effect"]',
                'required_entrypoint_readmes = ["workspace/README.md", "./state/README.md"]',
                'required_project_surface_files = ["README.md", "./NOTICE"]',
                '',
                '[root_groups]',
                'order = ["governed_source_surfaces", "repo_identity_and_bootstrap"]',
                '',
                '[root_groups.governed_source_surfaces]',
                'summary = "Source surfaces."',
                'admission = "Keep domain roots grouped."',
                'entries = ["workspace", "./state"]',
                '',
                '[root_groups.repo_identity_and_bootstrap]',
                'summary = "Identity surfaces."',
                'admission = "Keep only root entrypoints."',
                'entries = ["README.md", "./NOTICE", "./di-effect"]',
                '',
                '[local_root_runtime_exceptions]',
                'summary = "Ignored tool-local roots."',
                'admission = "Keep them disposable."',
                'ignored_dirs = ["./.pixi"]',
                '',
                '[local_root_host_state]',
                'summary = "Ignored host-local state."',
                'admission = "Keep it local only."',
                'ignored_dirs = ["./.idea", "./.vscode"]',
            ]
        )
        + '\n',
    )

    monkeypatch.setenv('DI_EFFECT_REPO_ROOT_LAYOUT_POLICY_PATH', str(policy_path))
    module = importlib.reload(repo_root_layout_policy)
    try:
        assert module.REPO_ROOT_ALLOWED_DIRS == ('workspace', 'state')
        assert module.REPO_ROOT_ALLOWED_FILES == ('README.md', 'NOTICE', 'di-effect')
        assert module.REPO_ROOT_REQUIRED_ENTRYPOINT_READMES == (
            'workspace/README.md',
            'state/README.md',
        )
        assert module.REPO_ROOT_REQUIRED_PROJECT_SURFACE_FILES == ('README.md', 'NOTICE')
        assert module.REPO_ROOT_LOCAL_RUNTIME_EXCEPTION_DIRS == ('.pixi',)
        assert module.REPO_ROOT_LOCAL_HOST_STATE_DIRS == ('.idea', '.vscode')
        assert module.REPO_ROOT_ENTRY_GROUPS == {
            'workspace': 'governed_source_surfaces',
            'state': 'governed_source_surfaces',
            'README.md': 'repo_identity_and_bootstrap',
            'NOTICE': 'repo_identity_and_bootstrap',
            'di-effect': 'repo_identity_and_bootstrap',
        }
    finally:
        monkeypatch.delenv('DI_EFFECT_REPO_ROOT_LAYOUT_POLICY_PATH', raising=False)
        importlib.reload(module)
