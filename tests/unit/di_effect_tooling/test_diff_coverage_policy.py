"""Tests for diff coverage policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.diff_coverage_policy as diff_coverage_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert diff_coverage_policy.DIFF_COVERAGE_DEFAULT_COVERAGE_JSON == 'coverage.json'
    assert diff_coverage_policy.DIFF_COVERAGE_DEFAULT_FAIL_UNDER == 95.0
    assert 'tests/' in diff_coverage_policy.DIFF_COVERAGE_IGNORED_PREFIXES


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'diff_coverage.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[defaults]',
                'coverage_json = "cov/out.json"',
                'head = "main"',
                'fail_under = 99.5',
                'show_missing = true',
                '',
                '[coverage]',
                'ignored_prefixes = ["foo", "bar/"]',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_DIFF_COVERAGE_POLICY_PATH', str(policy_path))
    module = importlib.reload(diff_coverage_policy)
    try:
        assert module.DIFF_COVERAGE_DEFAULT_COVERAGE_JSON == 'cov/out.json'
        assert module.DIFF_COVERAGE_DEFAULT_HEAD == 'main'
        assert module.DIFF_COVERAGE_DEFAULT_FAIL_UNDER == 99.5
        assert module.DIFF_COVERAGE_DEFAULT_SHOW_MISSING is True
        assert module.DIFF_COVERAGE_IGNORED_PREFIXES == ('foo/', 'bar/')
    finally:
        monkeypatch.delenv('DI_EFFECT_DIFF_COVERAGE_POLICY_PATH', raising=False)
        importlib.reload(module)
