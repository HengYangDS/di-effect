"""Tests for Cyclopts CLI runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.cli.runtime_support.frameworks.cyclopts as runtime_module

# ============================================================================
# Tests
# ============================================================================


def test_runtime_defers_cyclopts_import_until_used() -> None:
    real_import_module = importlib.import_module
    calls = []

    class _FakeCyclopts:
        App = object

    def _tracking_import(name: str, package: object = None) -> object:
        if name == 'cyclopts':
            calls.append(name)
            return _FakeCyclopts
        return real_import_module(name, package)

    importlib.import_module = _tracking_import
    try:
        reloaded = importlib.reload(runtime_module)
        assert calls == []
        assert reloaded.cyclopts.App is object
        assert calls == ['cyclopts']
    finally:
        importlib.import_module = real_import_module
        importlib.reload(runtime_module)


def test_run_cyclopts_app_passes_argv_and_normalizes_exit() -> None:
    captured = []

    def app(tokens: object = None, **kwargs: object) -> int:
        captured.append((tokens, kwargs, runtime_module.active_cyclopts_tokens()))
        return 7

    assert runtime_module.run_cyclopts_app(app, ['--demo']) == 7
    assert captured == [
        (
            ['--demo'],
            {
                'exit_on_error': False,
                'print_error': False,
                'result_action': 'return_int_as_exit_code_else_zero',
            },
            ('--demo',),
        )
    ]


def test_explicit_cyclopts_keys_accepts_split_and_equals_options() -> None:
    options = {
        'format_name': ('--format',),
        'output': ('--output',),
    }

    assert runtime_module.explicit_cyclopts_keys(
        options,
        tokens=['--format=json', '--other', '--output', 'target.md'],
    ) == {'format_name', 'output'}
