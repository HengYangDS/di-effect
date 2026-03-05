"""Tests for Python 3.6 compatibility policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from di_effect_tooling.repo import py36_compat_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert 'examples' in py36_compat_policy.PY36_COMPAT_EXTRA_ROOTS
    assert py36_compat_policy.PY36_COMPAT_DEFAULT_BASE
    assert '**/__pycache__/**' in py36_compat_policy.PY36_COMPAT_EXCLUDE_GLOBS


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'py36_compat.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[scan]',
                'extra_roots = ["examples", "scripts", "tools"]',
                'exclude_globs = ["docs/**", "var/**"]',
                '',
                '[diff]',
                'default_base = "origin/develop"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_PY36_COMPAT_POLICY_PATH', str(policy_path))
    module = importlib.reload(py36_compat_policy)
    try:
        assert module.PY36_COMPAT_EXTRA_ROOTS == ('examples', 'scripts', 'tools')
        assert module.PY36_COMPAT_EXCLUDE_GLOBS == ('docs/**', 'var/**')
        assert module.PY36_COMPAT_DEFAULT_BASE == 'origin/develop'
    finally:
        monkeypatch.delenv('DI_EFFECT_PY36_COMPAT_POLICY_PATH', raising=False)
        importlib.reload(module)
