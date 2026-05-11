"""Tests for command-kernel helper primitives."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

import pytest

import di_effect_tooling.cli.runtime_support.command as module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_run_local_prepared_command_allows_local_run_runner(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {}
    ctx = TestNamespace()

    def _fake_dispatch_prepared_command(**kwargs: object) -> int:
        calls['kwargs'] = dict(kwargs)
        return 17

    def _run(_args: object) -> int:
        return 0

    monkeypatch.setattr(module, '_dispatch_prepared_command', _fake_dispatch_prepared_command)

    code = module.run_local_prepared_command(
        {
            'ctx': ctx,
            'config_path': 'config.toml',
            'config_section': 'tools.run',
            'log_json': True,
            'flag': True,
        },
        runner=_run,
        script_path=Path(
            '/repo/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'
        ),
    )

    assert code == 17
    assert calls['kwargs']['ctx'] is ctx
    assert calls['kwargs']['config_path'] == 'config.toml'
    assert calls['kwargs']['config_section'] == 'tools.run'
    assert calls['kwargs']['log_json'] is True
    assert calls['kwargs']['script_path'] == Path(
        '/repo/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'
    )
    assert calls['kwargs']['prepare_kwargs'] == {'flag': True}
    assert calls['kwargs']['runner'] is _run
    assert calls['kwargs']['allow_local_boundary_runner'] is True


def test_build_single_command_entrypoint_tracks_forwarded_entrypoint_and_argv(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed = {}
    previous_argv = list(sys.argv)

    app, main, entrypoint_script_path = module.build_single_command_entrypoint(
        app_help='Demo command.',
        command=lambda: 0,
        default_script_path=Path('/repo/packages/demo.py'),
    )

    def _fake_run_typer_app(app_value: object, argv: object = None) -> int:
        observed['app'] = app_value
        observed['argv'] = tuple(argv or ())
        observed['script_path'] = entrypoint_script_path()
        return 9

    monkeypatch.setattr(module, 'run_typer_app', _fake_run_typer_app)

    assert entrypoint_script_path() == Path('/repo/packages/demo.py').resolve()

    code = main(
        ['--demo'],
        entrypoint_path=Path(
            '/repo/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'
        ),
    )

    assert code == 9
    assert observed['app'] is app
    assert observed['argv'] == ('--demo',)
    assert (
        observed['script_path']
        == Path(
            '/repo/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'
        ).resolve()
    )
    assert entrypoint_script_path() == Path('/repo/packages/demo.py').resolve()
    assert sys.argv == previous_argv
