"""Tests for root artifacts policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.root_artifacts_policy as root_artifacts_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert '.pytest_cache' in root_artifacts_policy.ROOT_ARTIFACTS
    assert '.coverage.*' in root_artifacts_policy.ROOT_GLOBS
    assert '*.db' in root_artifacts_policy.ROOT_SQLITE_GLOBS
    assert '.idea/shelf' in root_artifacts_policy.ROOT_PRESERVE_FIRST_ARTIFACTS


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'root_artifacts.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[root]',
                'artifacts = [".cache", "tmp-results"]',
                'globs = ["*.trace"]',
                'sqlite_globs = ["*.sqlite"]',
                'memory_placeholder_globs = ["*MEMORY*"]',
                'preserve_first_artifacts = [".idea/shelf"]',
            ]
        )
        + '\n',
    )

    monkeypatch.setenv('DI_EFFECT_ROOT_ARTIFACTS_POLICY_PATH', str(policy_path))
    module = importlib.reload(root_artifacts_policy)
    try:
        assert module.ROOT_ARTIFACTS == ('.cache', 'tmp-results')
        assert module.ROOT_GLOBS == ('*.trace',)
        assert module.ROOT_SQLITE_GLOBS == ('*.sqlite',)
        assert module.ROOT_MEMORY_PLACEHOLDER_GLOBS == ('*MEMORY*',)
        assert module.ROOT_PRESERVE_FIRST_ARTIFACTS == ('.idea/shelf',)
    finally:
        monkeypatch.delenv('DI_EFFECT_ROOT_ARTIFACTS_POLICY_PATH', raising=False)
        importlib.reload(module)
