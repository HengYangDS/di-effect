"""Tests for package build targets policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.package_build_targets_policy as package_build_targets_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert package_build_targets_policy.PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES == ('src',)
    assert package_build_targets_policy.PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX == '/src/'
    assert package_build_targets_policy.PACKAGE_BUILD_TARGETS_EXPECTED_FORCE_INCLUDE == (
        ('../../LICENSE', 'LICENSE'),
        ('../../NOTICE', 'NOTICE'),
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'package_build_targets.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[wheel]',
                'expected_sources = ["src", "generated"]',
                'include_prefix = "/x/"',
                '',
                '[legal_force_include]',
                '"../../LICENSE" = "LICENSE"',
                '"../../NOTICE" = "NOTICE"',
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
        assert module.PACKAGE_BUILD_TARGETS_EXPECTED_FORCE_INCLUDE == (
            ('../../LICENSE', 'LICENSE'),
            ('../../NOTICE', 'NOTICE'),
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_PACKAGE_BUILD_TARGETS_POLICY_PATH', raising=False)
        importlib.reload(module)
