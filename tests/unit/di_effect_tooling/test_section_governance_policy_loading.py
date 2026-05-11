"""Tests for section governance policy loading helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.section_governance.policy.loading as section_governance_policy
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS
from tests._factories import repository_root
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert (
        section_governance_policy.SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH
        == '.config/tooling/repo/section_governance.toml'
    )
    assert section_governance_policy.SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH
    assert section_governance_policy.SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH is None
    assert section_governance_policy.SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE


def test_default_policy_covers_all_tracked_extensionless_githook_entrypoints() -> None:
    root = repository_root()
    policy = section_governance_policy.load_policy(
        root / section_governance_policy.SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH
    )
    profiles = {profile.name: profile for profile in policy.profiles}

    assert profiles['python-githooks-entrypoints'].files == GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS


def test_default_policy_marks_dedicated_profiles_route_exclusive() -> None:
    root = repository_root()
    policy = section_governance_policy.load_policy(
        root / section_governance_policy.SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH
    )
    profiles = {profile.name: profile for profile in policy.profiles}

    assert profiles['justfile-structure'].route_exclusive is True
    assert profiles['precommit-structure'].route_exclusive is True
    assert profiles['root-critical'].route_exclusive is True
    assert profiles['governance-python-command-surfaces'].route_exclusive is True
    assert profiles['python-githooks-entrypoints'].route_exclusive is True
    assert profiles['python-githooks-private-packages'].patterns == (
        '.githooks/_*/__init__.py',
        '.githooks/_*/**/__init__.py',
    )
    assert profiles['python-githooks-private-packages'].route_exclusive is True
    assert profiles['python-githooks-private-modules'].patterns == ('.githooks/_*/**/*.py',)
    assert profiles['python-githooks-private-modules'].exclude_patterns == (
        '.githooks/_*/__init__.py',
        '.githooks/_*/**/__init__.py',
    )
    assert profiles['python-githooks-private-modules'].section_order == (
        'Imports',
        'Types and Constants',
        'Config',
        'Public API',
        'Private Helpers',
        'Main',
        'Entrypoint',
        'Module State',
    )
    assert profiles['python-githooks-private-modules'].route_exclusive is True


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'section_governance.toml'
    write_toml_mapping_text_file(
        policy_path,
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
    )
    monkeypatch.setenv('DI_EFFECT_SECTION_GOVERNANCE_POLICY_PATH', str(policy_path))
    try:
        assert section_governance_policy.resolve_env_policy_defaults() == (
            'custom/exceptions.toml',
            'baselines/section.json',
            'critical-root',
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_SECTION_GOVERNANCE_POLICY_PATH', raising=False)
        importlib.reload(section_governance_policy)


def test_policy_loads_external_route_exclusive_profile_metadata(tmp_path: Path) -> None:
    policy_path = tmp_path / 'section_governance.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[meta]',
                'version = 2',
                'owner = "architecture-committee"',
                'updated = "2026-04-21"',
                '',
                '[scan]',
                'include_globs = ["**/*"]',
                'exclude_globs = ["**/*.md"]',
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
                '',
                '[[profiles]]',
                'name = "special-python"',
                'patterns = ["special/**/*.py"]',
                'route_exclusive = true',
                '',
                '[[profiles]]',
                'name = "python"',
                'patterns = ["**/*.py"]',
            ]
        )
        + '\n',
    )

    policy = section_governance_policy.load_policy(policy_path)
    profiles = {profile.name: profile for profile in policy.profiles}

    assert profiles['special-python'].patterns == ('special/**/*.py',)
    assert profiles['special-python'].route_exclusive is True
    assert profiles['python'].patterns == ('**/*.py',)
    assert profiles['python'].route_exclusive is False
