"""Tests for package metadata policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.package_metadata_policy as package_metadata_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert package_metadata_policy.PACKAGE_METADATA_CANONICAL_PACKAGE == 'di-effect-core'


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'package_metadata.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[defaults]',
                'canonical_package = "di-effect-foo"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_PACKAGE_METADATA_POLICY_PATH', str(policy_path))
    module = importlib.reload(package_metadata_policy)
    try:
        assert module.PACKAGE_METADATA_CANONICAL_PACKAGE == 'di-effect-foo'
    finally:
        monkeypatch.delenv('DI_EFFECT_PACKAGE_METADATA_POLICY_PATH', raising=False)
        importlib.reload(module)
