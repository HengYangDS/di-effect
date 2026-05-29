"""Tests for di_effect_tooling.repo.ci.template_policy."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.ci.template_policy as template_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert template_policy.CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH.endswith(
        'templates/hosted/github-actions.yml'
    )
    assert template_policy.CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH.endswith(
        'templates/hosted/gitlab-ci.yml'
    )
    assert template_policy.CI_TEMPLATE_CONSISTENCY_SHARED_REQUIRED_TOKENS


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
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
    module = importlib.reload(template_policy)
    try:
        assert module.CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH == 'ci/gh.yml'
        assert module.CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH == 'ci/gl.yml'
        assert module.CI_TEMPLATE_CONSISTENCY_SHARED_REQUIRED_TOKENS == ('TOKEN_A', 'TOKEN_B')
    finally:
        monkeypatch.delenv('DI_EFFECT_CI_TEMPLATE_CONSISTENCY_POLICY_PATH', raising=False)
        importlib.reload(module)
