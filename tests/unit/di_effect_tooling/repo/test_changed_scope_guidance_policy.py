"""Tests for changed-scope guidance policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.governance.scope._guidance.policy as changed_scope_guidance_policy
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    policy = changed_scope_guidance_policy.load_changed_scope_guidance_policy()
    assert 'docs/**/*.md' in policy.scan_targets
    labels = [item[0] for item in policy.patterns]
    assert 'governance-facts materialization guidance without explicit scope' in labels
    assert 'policy changed-scope guidance without explicit scope' in labels
    assert 'changed-tests guidance without explicit scope' in labels


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'changed_scope_guidance.toml'
    write_toml_mapping(
        policy_path,
        {
            'scan': {'targets': ['docs/**/*.txt']},
            'ignore': {'block': [{'start': '<!-- START -->', 'end': '<!-- END -->'}]},
            'patterns': [{'label': 'demo', 'regex': 'abc'}],
            'guidance': {'segments': ['use explicit scope']},
        },
    )
    monkeypatch.setenv('DI_EFFECT_CHANGED_SCOPE_GUIDANCE_POLICY_PATH', str(policy_path))
    module = importlib.reload(changed_scope_guidance_policy)
    try:
        policy = module.load_changed_scope_guidance_policy()
        assert policy.scan_targets == ('docs/**/*.txt',)
        assert policy.ignore_blocks == (('<!-- START -->', '<!-- END -->'),)
        labels = [item[0] for item in policy.patterns]
        assert 'demo' in labels
        assert 'governance-facts materialization guidance without explicit scope' in labels
        assert 'policy changed-scope guidance without explicit scope' in labels
        assert policy.guidance_hint == 'use explicit scope'
    finally:
        monkeypatch.delenv('DI_EFFECT_CHANGED_SCOPE_GUIDANCE_POLICY_PATH', raising=False)
        importlib.reload(module)
