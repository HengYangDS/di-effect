"""Shared assertions for canonical command-kernel CLI tests."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Type

import pytest

from di_effect_tooling.cli.runtime_support.binding import resolve_runtime_path
from tests._namespace import TestNamespace

# ============================================================================
# Public API
# ============================================================================


def assert_run_prepares_cli_args_before_dispatch(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    *,
    run_kwargs: Mapping[str, object],
    expected_fields: Mapping[str, object],
    expected_script_path: Optional[Path] = None,
    ctx_args: Sequence[str] = (),
    expected_run_tail: Sequence[object] = (),
    dispatch_attr: Optional[str] = None,
    command_attr: Optional[str] = None,
) -> None:
    """Assert that one `run()` wrapper prepares CLI args before dispatch."""
    calls = {}
    ctx = TestNamespace(args=list(ctx_args))
    dispatch_target = dispatch_attr or _resolve_dispatch_attr(module)

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        applied_attr = kwargs.get('applied_attr')
        payload = {
            key: value
            for key, value in kwargs.items()
            if key
            not in {'config_path', 'config_section', 'log_json', 'script_path', 'applied_attr'}
        }
        args = TestNamespace(**payload)
        if applied_attr:
            setattr(args, applied_attr, {})
        return args

    def _fake_run(*args: object, **kwargs: object) -> int:
        calls['run_args'] = args[0]
        calls['run_call_args'] = args
        calls['run_call_kwargs'] = kwargs
        return 17

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args, raising=False)
    dispatch_owner, dispatch_name = _resolve_dispatch_target(module, dispatch_target)
    monkeypatch.setattr(dispatch_owner, dispatch_name, _fake_run)
    if hasattr(module, 'validate_evidence_options'):
        monkeypatch.setattr(module, 'validate_evidence_options', lambda *_args, **_kwargs: None)
    if hasattr(module, '_validate_fallback'):
        monkeypatch.setattr(module, '_validate_fallback', lambda *_args, **_kwargs: None)

    code = _invoke_command_surface(
        module,
        command_attr=command_attr,
        ctx=ctx,
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
        **dict(run_kwargs),
    )

    assert code == 17
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['config_path'] == 'config.toml'
    assert calls['prepare_kwargs']['config_section'] == 'tools.run'
    assert calls['prepare_kwargs']['log_json'] is True
    assert calls['prepare_kwargs']['script_path'] == (
        Path(expected_script_path)
        if expected_script_path is not None
        else resolve_runtime_path(
            path=None,
            namespace=module.__dict__,
            role='script_path',
        )
    )
    for field, value in expected_fields.items():
        assert getattr(calls['run_args'], field) == value
    assert calls['run_call_args'][1:] == tuple(expected_run_tail)


def assert_run_passes_explicit_runner(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    *,
    run_kwargs: Mapping[str, object],
    expected_fields: Mapping[str, object],
    runner_attr: str,
    ctx_args: Sequence[str] = (),
    expected_runner_args: Optional[Sequence[object]] = None,
    expected_runner_kwargs: Optional[Mapping[str, object]] = None,
    expected_overrides: Optional[Mapping[str, object]] = None,
    expected_bad_parameter_errors: Optional[Sequence[Type[Exception]]] = None,
    command_attr: Optional[str] = None,
) -> None:
    """Assert that one `run()` wrapper passes an explicit canonical runner."""
    calls = {}
    ctx = TestNamespace(args=list(ctx_args))
    runner_owner, runner_name = _resolve_dispatch_target(module, runner_attr)
    expected_runner = getattr(runner_owner, runner_name)

    def _capture_dispatch(helper_name: str) -> object:
        def _fake_dispatch(command_locals: object, **kwargs: object) -> int:
            calls['helper_name'] = helper_name
            calls['command_locals'] = dict(command_locals)
            calls['kwargs'] = dict(kwargs)
            return 17

        return _fake_dispatch

    def _fake_run_prepared_command(command_locals: object, **kwargs: object) -> int:
        calls['command_locals'] = dict(command_locals)
        calls['kwargs'] = dict(kwargs)
        calls['helper_name'] = 'run_prepared_command'
        return 17

    monkeypatch.setattr(module, 'run_prepared_command', _fake_run_prepared_command, raising=False)
    if hasattr(module, 'run_local_prepared_command'):
        monkeypatch.setattr(
            module,
            'run_local_prepared_command',
            _capture_dispatch('run_local_prepared_command'),
        )

    code = _invoke_command_surface(
        module,
        command_attr=command_attr,
        ctx=ctx,
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
        **dict(run_kwargs),
    )

    assert code == 17
    assert calls['command_locals']['ctx'] is ctx
    assert calls['command_locals']['config_path'] == 'config.toml'
    assert calls['command_locals']['config_section'] == 'tools.run'
    assert calls['command_locals']['log_json'] is True
    for field, value in expected_fields.items():
        assert calls['command_locals'][field] == value
    actual_runner = calls['kwargs']['runner']
    assert actual_runner is expected_runner or (
        getattr(actual_runner, '__module__', None) == getattr(expected_runner, '__module__', None)
        and getattr(actual_runner, '__qualname__', None)
        == getattr(expected_runner, '__qualname__', None)
    )
    if getattr(expected_runner, '__module__', None) == module.__name__:
        runner_name = str(getattr(expected_runner, '__name__', '') or '')
        if calls.get('helper_name') != 'run_local_prepared_command':
            assert runner_name.startswith('_')
    if expected_runner_args is not None:
        assert calls['kwargs']['runner_args'] == tuple(expected_runner_args)
    if expected_runner_kwargs is not None:
        assert calls['kwargs']['runner_kwargs'] == dict(expected_runner_kwargs)
    if expected_overrides is not None:
        assert calls['kwargs']['overrides'] == dict(expected_overrides)
    if expected_bad_parameter_errors is not None:
        assert calls['kwargs']['bad_parameter_errors'] == tuple(expected_bad_parameter_errors)
    return calls


def assert_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch, module: object) -> None:
    """Assert that one module `main()` delegates to `run_app`."""
    if hasattr(module, 'run_app'):
        monkeypatch.setattr(module, 'run_app', lambda app: 9)
    elif hasattr(module, '_SUPPORT') and hasattr(module._SUPPORT, 'run_app'):
        monkeypatch.setattr(module._SUPPORT, 'run_app', lambda app: 9)
    elif callable(getattr(module, 'main', None)) and hasattr(module, 'app'):
        import di_effect_tooling.cli.runtime_support.entrypoint as entrypoint

        calls = {}

        def fake_run_typer_app(app: object, argv: object = None, prog_name: object = None) -> int:
            calls['app'] = app
            calls['argv'] = argv
            calls['prog_name'] = prog_name
            return 9

        monkeypatch.setattr(entrypoint, 'run_typer_app', fake_run_typer_app)
        assert module.main() == 9
        assert calls == {'app': module.app, 'argv': None, 'prog_name': None}
        return
    else:
        raise AssertionError('module has no run_app surface to patch')
    assert module.main() == 9


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_dispatch_attr(module: object) -> str:
    """Resolve the canonical dispatch target for one wrapper module."""
    module_stem = Path(module.__file__).stem
    public_targets = [
        name
        for name in dir(module)
        if name.startswith('run_')
        and callable(getattr(module, name))
        and getattr(getattr(module, name), '__module__', None) == module.__name__
    ]
    if hasattr(module, 'run_local_prepared_command') and len(public_targets) == 1:
        return public_targets[0]
    if hasattr(module, '_run'):
        return '_run'
    private_exact = f'_run_{module_stem}'
    if callable(getattr(module, private_exact, None)) and (
        getattr(getattr(module, private_exact), '__module__', None) == module.__name__
    ):
        return private_exact
    if len(public_targets) == 1:
        return public_targets[0]
    private_targets = [
        name
        for name in dir(module)
        if name.startswith('_run_')
        and callable(getattr(module, name))
        and getattr(getattr(module, name), '__module__', None) == module.__name__
    ]
    if len(private_targets) == 1:
        return private_targets[0]
    return module_stem


def _resolve_dispatch_target(module: object, dispatch_attr: str) -> Tuple[object, str]:
    """Return the owner object plus attribute name for one dispatch target path."""
    parts = [part for part in str(dispatch_attr).split('.') if part]
    if not parts:
        raise AssertionError('dispatch target path must not be empty')
    owner = module
    for part in parts[:-1]:
        owner = getattr(owner, part)
    return owner, parts[-1]


def _invoke_command_surface(
    module: object,
    *,
    command_attr: Optional[str] = None,
    **kwargs: object,
) -> int:
    """Invoke one wrapper-style `run` surface or one named package-owned command surface."""
    if command_attr:
        command = getattr(module, command_attr, None)
        if callable(command):
            return command(**kwargs)
        msg = f'module has no callable command attribute: {command_attr}'
        raise AssertionError(msg)
    if callable(getattr(module, 'run', None)):
        return module.run(**kwargs)
    command = getattr(module, 'command', None)
    if callable(command):
        return command(**kwargs)
    raise AssertionError('module has no callable run/command surface')
