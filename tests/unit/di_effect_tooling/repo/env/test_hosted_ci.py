"""Tests for hosted CI environment detection."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.env.hosted_ci as module

# ============================================================================
# Tests
# ============================================================================


def test_is_hosted_ci_environment_rejects_empty_or_false_values() -> None:
    assert module.is_hosted_ci_environment({}) is False
    assert module.is_hosted_ci_environment({'CI': '0'}) is False
    assert module.is_hosted_ci_environment({'GITHUB_ACTIONS': 'false'}) is False
    assert module.is_hosted_ci_environment({'GITLAB_CI': 'off'}) is False


def test_is_hosted_ci_environment_accepts_any_truthy_provider_marker() -> None:
    assert module.is_hosted_ci_environment({'CI': 'true'}) is True
    assert module.is_hosted_ci_environment({'GITHUB_ACTIONS': '1'}) is True
    assert module.is_hosted_ci_environment({'GITLAB_CI': 'yes'}) is True
    assert module.is_hosted_ci_environment({'CI': 'buildkite'}) is True
