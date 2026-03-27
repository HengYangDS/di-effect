"""Tests for section governance policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.section_governance_policy as section_governance_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert (
        section_governance_policy.SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH
        == '.config/tooling/repo/section_governance.toml'
    )
    assert section_governance_policy.SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH
    assert section_governance_policy.SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH is None
    assert section_governance_policy.SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'section_governance.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[meta]',
                'version = 2',
                'owner = "architecture-committee"',
                'updated = "2026-03-07"',
                'exception_registry = "./custom/exceptions.toml"',
                'trend_baseline = "./baselines/section.json"',
                'root_critical_profile = "critical-root"',
                '',
                '[scan]',
                'include_globs = ["**/*"]',
                'exclude_globs = ["**/*.md"]',
                'markdown_suffixes = [".md"]',
                '',
                '[rules]',
                'trim_trailing_whitespace = true',
                'normalize_header_prefix_space = true',
                'forbid_blank_between_divider_and_header = true',
                'forbid_blank_between_header_and_divider = true',
                'normalize_final_newline = true',
                'enforce_consistent_divider_style = false',
                'min_divider_length = 10',
                'allowed_divider_chars = "=-"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_SECTION_GOVERNANCE_POLICY_PATH', str(policy_path))
    module = importlib.reload(section_governance_policy)
    try:
        assert module.SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH == 'custom/exceptions.toml'
        assert module.SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH == 'baselines/section.json'
        assert module.SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE == 'critical-root'
    finally:
        monkeypatch.delenv('DI_EFFECT_SECTION_GOVERNANCE_POLICY_PATH', raising=False)
        importlib.reload(module)
