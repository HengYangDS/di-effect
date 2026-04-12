"""Tests for CI template consistency policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.ci_template_consistency_policy as ci_template_consistency_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert ci_template_consistency_policy.CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH.endswith(
        'github-actions.yml.template'
    )
    assert ci_template_consistency_policy.CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH.endswith(
        'gitlab-ci.yml.template'
    )
    assert ci_template_consistency_policy.CI_TEMPLATE_CONSISTENCY_SHARED_REQUIRED_TOKENS


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'ci_template_consistency.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'github_template = "./ci/gh.yml"',
                'gitlab_template = "./ci/gl.yml"',
                '',
                '[rules]',
                'shared_required_tokens = ["TOKEN_A", "TOKEN_B"]',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_CI_TEMPLATE_CONSISTENCY_POLICY_PATH', str(policy_path))
    module = importlib.reload(ci_template_consistency_policy)
    try:
        assert module.CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH == 'ci/gh.yml'
        assert module.CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH == 'ci/gl.yml'
        assert module.CI_TEMPLATE_CONSISTENCY_SHARED_REQUIRED_TOKENS == ('TOKEN_A', 'TOKEN_B')
    finally:
        monkeypatch.delenv('DI_EFFECT_CI_TEMPLATE_CONSISTENCY_POLICY_PATH', raising=False)
        importlib.reload(module)
