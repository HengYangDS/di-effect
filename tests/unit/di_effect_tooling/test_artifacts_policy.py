"""Tests for artifacts policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.artifacts.policy as artifacts_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert artifacts_policy.VAR_ARTIFACT_SUBDIRS == (
        'agentic',
        'autonomy',
        'compliance',
        'maintenance',
        'work_tracking',
        'docs',
        'handoffs',
        'learning',
        'openspec',
        'refactor',
        'skills',
        'completions',
        'diagrams',
        'e2e',
        'golden_path',
        'ir-cas',
    )
    assert 'system' in artifacts_policy.VAR_CANONICAL_DIRS
    assert 'tools/airflow/logs' in artifacts_policy.TOOLS_STATE_PATTERNS
    assert artifacts_policy.TOOLS_CACHE_PATTERNS == ('tools/**/__pycache__',)


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'artifacts.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[var]',
                'artifact_subdirs = ["reports"]',
                '',
                '[tools]',
                'state_patterns = ["tools/x/state"]',
                'cache_patterns = ["tools/x/cache"]',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_ARTIFACT_POLICY_PATH', str(policy_path))
    module = importlib.reload(artifacts_policy)
    try:
        assert module.VAR_ARTIFACT_SUBDIRS == ('reports',)
        assert module.TOOLS_STATE_PATTERNS == ('tools/x/state',)
        assert module.TOOLS_CACHE_PATTERNS == ('tools/x/cache',)
    finally:
        monkeypatch.delenv('DI_EFFECT_ARTIFACT_POLICY_PATH', raising=False)
        importlib.reload(module)
