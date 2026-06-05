"""Tests for Cyclopts CLI runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from collections.abc import Mapping

import pytest

import di_effect_tooling.cli.runtime_support.frameworks.cyclopts as runtime_module
from tests._namespace import TestNamespace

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


def test_run_cyclopts_app_installs_docstring_parser_runtime_adapter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []

    def _fake_install_docstring_parser_runtime_adapter() -> None:
        calls.append('installed')

    def app(tokens: object = None, **kwargs: object) -> int:  # noqa: ARG001
        calls.append('app')
        return 0

    monkeypatch.setattr(
        runtime_module,
        'install_docstring_parser_runtime_adapter',
        _fake_install_docstring_parser_runtime_adapter,
    )

    assert runtime_module.run_cyclopts_app(app, ['--help']) == 0
    assert calls == ['installed', 'app']


def test_explicit_cyclopts_keys_accepts_split_and_equals_options() -> None:
    options = {
        'format_name': ('--format',),
        'output': ('--output',),
    }

    assert runtime_module.explicit_cyclopts_keys(
        options,
        tokens=['--format=json', '--other', '--output', 'target.md'],
    ) == {'format_name', 'output'}


def test_run_cyclopts_prepared_command_applies_post_prepare_and_dispatches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: dict[str, object] = {}

    def _fake_prepare(command_locals: Mapping[str, object], **kwargs: object) -> TestNamespace:
        calls['command_locals'] = dict(command_locals)
        calls['prepare_kwargs'] = dict(kwargs)
        return TestNamespace(paths=['direct.py'], targets_file='targets.txt')

    def _post_prepare(args: TestNamespace) -> TestNamespace:
        args.paths = [*args.paths, 'from-file.py']
        return args

    def _runner(args: TestNamespace) -> int:
        calls['runner_args'] = args
        return 17

    monkeypatch.setattr(runtime_module, 'prepare_cyclopts_callback_args', _fake_prepare)

    code = runtime_module.run_cyclopts_prepared_command(
        {'paths': ['direct.py'], 'targets_file': 'targets.txt'},
        explicit_options={'targets_file': ('--targets-file',)},
        runner=_runner,
        ignore=('paths',),
        post_prepare=_post_prepare,
    )

    assert code == 17
    assert calls['prepare_kwargs'] == {
        'explicit_options': {'targets_file': ('--targets-file',)},
        'script_path': None,
        'namespace': None,
        'ignore': ('paths',),
    }
    assert calls['runner_args'].paths == ['direct.py', 'from-file.py']
