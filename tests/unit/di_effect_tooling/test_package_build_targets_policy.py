"""Tests for package build targets policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from di_effect_tooling.repo import package_build_targets_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert package_build_targets_policy.PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES == ('src',)
    assert package_build_targets_policy.PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX == '/src/'


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'package_build_targets.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[wheel]',
                'expected_sources = ["src", "generated"]',
                'include_prefix = "/x/"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_PACKAGE_BUILD_TARGETS_POLICY_PATH', str(policy_path))
    module = importlib.reload(package_build_targets_policy)
    try:
        assert module.PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES == ('src', 'generated')
        assert module.PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX == '/x/'
    finally:
        monkeypatch.delenv('DI_EFFECT_PACKAGE_BUILD_TARGETS_POLICY_PATH', raising=False)
        importlib.reload(module)
