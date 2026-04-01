"""Tests for compat imports policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.compat_imports_policy as compat_imports_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert 'contextvars' in compat_imports_policy.COMPAT_IMPORTS_DISALLOWED_MODULES
    assert 'graphlib' in compat_imports_policy.COMPAT_IMPORTS_DISALLOWED_MODULES
    assert 'patches' in compat_imports_policy.COMPAT_IMPORTS_DISALLOWED_MODULES
    assert 'attrs' in compat_imports_policy.COMPAT_IMPORTS_DISALLOWED_RUNTIME_MODULES
    assert (
        'functools',
        'cache',
    ) in compat_imports_policy.COMPAT_IMPORTS_DISALLOWED_STDLIB_MODULE_SYMBOLS
    assert (
        'functools',
        'cached_property',
    ) in compat_imports_policy.COMPAT_IMPORTS_DISALLOWED_STDLIB_MODULE_SYMBOLS
    assert (
        'contextlib',
        'asynccontextmanager',
    ) in compat_imports_policy.COMPAT_IMPORTS_DISALLOWED_STDLIB_MODULE_SYMBOLS
    assert (
        'functools',
        'singledispatchmethod',
    ) in compat_imports_policy.COMPAT_IMPORTS_DISALLOWED_STDLIB_MODULE_SYMBOLS
    assert 'Protocol' in compat_imports_policy.COMPAT_IMPORTS_DISALLOWED_TYPING_SYMBOLS
    assert (
        compat_imports_policy.COMPAT_IMPORTS_REQUIRED_TYPING_EXTENSIONS_DEPENDENCY
        == 'typing-extensions'
    )
    assert '.githooks' in compat_imports_policy.COMPAT_IMPORTS_EXTRA_PATHS
    assert 'conftest.py' in compat_imports_policy.COMPAT_IMPORTS_EXTRA_PATHS
    assert 'repo_path_bootstrap.py' in compat_imports_policy.COMPAT_IMPORTS_EXTRA_PATHS
    assert 'scripts' in compat_imports_policy.COMPAT_IMPORTS_EXTRA_PATHS
    assert 'sitecustomize.py' in compat_imports_policy.COMPAT_IMPORTS_EXTRA_PATHS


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
                'disallowed_runtime_modules = ["attrs"]',
                'disallowed_stdlib_module_symbols = ["functools:cached_property"]',
                'disallowed_typing_symbols = ["Protocol", "Final"]',
                'disallowed_backports = ["bp_mod"]',
                'disallowed_stdlib = ["dataclasses"]',
                'required_typing_extensions_dependency = "typing-extensions"',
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
        assert module.COMPAT_IMPORTS_DISALLOWED_RUNTIME_MODULES == ('attrs',)
        assert module.COMPAT_IMPORTS_DISALLOWED_STDLIB_MODULE_SYMBOLS == (
            ('functools', 'cached_property'),
        )
        assert module.COMPAT_IMPORTS_DISALLOWED_TYPING_SYMBOLS == ('Protocol', 'Final')
        assert module.COMPAT_IMPORTS_DISALLOWED_BACKPORTS == ('bp_mod',)
        assert module.COMPAT_IMPORTS_REQUIRED_TYPING_EXTENSIONS_DEPENDENCY == 'typing-extensions'
        assert module.COMPAT_IMPORTS_SCRIPT_TOML_MODULES == ('tomli',)
    finally:
        monkeypatch.delenv('DI_EFFECT_COMPAT_IMPORTS_POLICY_PATH', raising=False)
        importlib.reload(module)
