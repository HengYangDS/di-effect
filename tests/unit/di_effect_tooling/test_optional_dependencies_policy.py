"""Tests for optional dependencies policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.optional_dependencies_policy as optional_dependencies_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert optional_dependencies_policy.OPTIONAL_DEPENDENCIES_USAGE_PATTERN
    assert 'di-effect-compat' in optional_dependencies_policy.OPTIONAL_DEPENDENCIES_IGNORE_UNUSED


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'optional_dependencies.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'optional_usage_regex = "optional\\\\("',
                '',
                '[[ignore_unused]]',
                'package = "pkg-a"',
                'deps = ["dep1", "dep2"]',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_OPTIONAL_DEPENDENCIES_POLICY_PATH', str(policy_path))
    module = importlib.reload(optional_dependencies_policy)
    try:
        assert module.OPTIONAL_DEPENDENCIES_IGNORE_UNUSED == {'pkg-a': ('dep1', 'dep2')}
        assert module.OPTIONAL_DEPENDENCIES_USAGE_PATTERN.pattern.startswith('optional')
    finally:
        monkeypatch.delenv('DI_EFFECT_OPTIONAL_DEPENDENCIES_POLICY_PATH', raising=False)
        importlib.reload(module)
