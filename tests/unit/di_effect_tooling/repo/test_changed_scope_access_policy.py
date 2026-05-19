"""Tests for changed-scope access policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.governance.scope._access.policy as policy_module
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    policy = policy_module.load_changed_scope_access_policy()

    assert Path('packages') in policy.scan_roots
    assert Path('.githooks') in policy.scan_roots
    assert '.py' in policy.scan_suffixes
    assert 'git_changed_files' in policy.git_reader_tokens
    assert 'git_diff_files' in policy.git_reader_tokens
    assert 'git_diff_text' in policy.git_reader_tokens
    assert 'load_changed_scope_paths' in policy.control_plane_reader_tokens
    assert 'load_frontloaded_changed_scope_paths' in policy.control_plane_reader_tokens
    assert policy.fail_on_stale_allowlist is True
    assert (
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/changed_scope/'
            'scope_materialization.py'
        )
        in policy.git_reader_allowed_paths
    )
    assert (
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/changed_scope/'
            'scope_materialization.py'
        )
        in policy.control_plane_reader_allowed_paths
    )


def test_default_allowlisted_paths_exist_in_repo() -> None:
    root = repository_root()
    policy = policy_module.load_changed_scope_access_policy()

    missing = [
        path.as_posix() for path in policy.git_reader_allowed_paths if not (root / path).is_file()
    ]
    missing.extend(
        path.as_posix()
        for path in policy.control_plane_reader_allowed_paths
        if not (root / path).is_file()
    )

    assert missing == []


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'changed_scope_access.toml'
    write_toml_mapping(
        policy_path,
        {
            'scan': {
                'roots': ['packages'],
                'suffixes': ['.pyi'],
            },
            'allow': {
                'git_reader_paths': [
                    './packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'
                ],
                'control_plane_reader_paths': ['./packages/scope.py'],
            },
            'rules': {
                'git_reader_tokens': ['git_changed_files'],
                'control_plane_reader_tokens': ['load_changed_scope_paths'],
                'fail_on_stale_allowlist': False,
            },
            'guidance': {
                'segments': ['first', 'second'],
            },
        },
    )
    monkeypatch.setenv(policy_module.CHANGED_SCOPE_ACCESS_POLICY_ENV, str(policy_path))
    policy_module.load_changed_scope_access_policy.cache_clear()
    module = importlib.reload(policy_module)
    try:
        policy = module.load_changed_scope_access_policy()
        assert policy.scan_roots == (Path('packages'),)
        assert policy.scan_suffixes == ('.pyi',)
        assert policy.git_reader_allowed_paths == (
            Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'),
        )
        assert policy.control_plane_reader_allowed_paths == (Path('packages/scope.py'),)
        assert policy.git_reader_tokens == ('git_changed_files',)
        assert policy.control_plane_reader_tokens == ('load_changed_scope_paths',)
        assert policy.fail_on_stale_allowlist is False
        assert policy.guidance_hint == 'first; second'
    finally:
        monkeypatch.delenv(policy_module.CHANGED_SCOPE_ACCESS_POLICY_ENV, raising=False)
        module.load_changed_scope_access_policy.cache_clear()
        importlib.reload(module)
