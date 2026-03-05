"""Tests for compat imports policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from di_effect_tooling.repo import compat_imports_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert 'patches' in compat_imports_policy.COMPAT_IMPORTS_DISALLOWED_MODULES
    assert 'scripts' in compat_imports_policy.COMPAT_IMPORTS_EXTRA_PATHS


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'compat_imports.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[scan]',
                'extra_paths = ["alpha", "beta"]',
                '',
                '[rules]',
                'disallowed_modules = ["legacy"]',
                'disallowed_backports = ["bp_mod"]',
                'disallowed_stdlib = ["dataclasses"]',
                'script_toml_modules = ["tomli"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_COMPAT_IMPORTS_POLICY_PATH', str(policy_path))
    module = importlib.reload(compat_imports_policy)
    try:
        assert module.COMPAT_IMPORTS_EXTRA_PATHS == ('alpha', 'beta')
        assert module.COMPAT_IMPORTS_DISALLOWED_MODULES == ('legacy',)
        assert module.COMPAT_IMPORTS_DISALLOWED_BACKPORTS == ('bp_mod',)
        assert module.COMPAT_IMPORTS_SCRIPT_TOML_MODULES == ('tomli',)
    finally:
        monkeypatch.delenv('DI_EFFECT_COMPAT_IMPORTS_POLICY_PATH', raising=False)
        importlib.reload(module)
