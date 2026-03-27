"""Tests for compat public API policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.compat_public_api_policy as compat_public_api_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert 'cache.py' in compat_public_api_policy.COMPAT_PUBLIC_API_TARGET_MODULES
    assert 'zoneinfo.py' in compat_public_api_policy.COMPAT_PUBLIC_API_TARGET_MODULES


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'compat_public_api.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[scan]',
                'target_modules = ["alpha.py", "beta.py"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_COMPAT_PUBLIC_API_POLICY_PATH', str(policy_path))
    module = importlib.reload(compat_public_api_policy)
    try:
        assert module.COMPAT_PUBLIC_API_TARGET_MODULES == ('alpha.py', 'beta.py')
    finally:
        monkeypatch.delenv('DI_EFFECT_COMPAT_PUBLIC_API_POLICY_PATH', raising=False)
        importlib.reload(module)
