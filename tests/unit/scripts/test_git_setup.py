"""Tests for scripts.git.setup."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.git import setup as module

# ============================================================================
# Tests
# ============================================================================


def test_run_cli_uses_prepared_args_for_optional_steps(monkeypatch, tmp_path) -> None:
    calls = []
    ctx = object()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls.append(('prepare', ctx_value, kwargs))
        return SimpleNamespace(global_prune=True, skip_maintenance_register=False)

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_configure_local', lambda root: calls.append(('local', root)))
    monkeypatch.setattr(module, '_configure_global', lambda: calls.append(('global',)))
<<<<<<< HEAD
    monkeypatch.setattr(module, '_register_maintenance', lambda root: calls.append(('register', root)))

    code = module.run_cli(
        ctx=ctx,
        global_prune=False,
        skip_maintenance_register=True,
        config_path='config.toml',
        config_section='tools.git_setup',
        log_json=True,
    )

    assert code == 0
    assert calls[0][0] == 'prepare'
    assert calls[0][1] is ctx
    assert calls[0][2]['config_path'] == 'config.toml'
    assert calls[0][2]['config_section'] == 'tools.git_setup'
    assert calls[0][2]['log_json'] is True
    assert calls[0][2]['script_path'] == module.Path(module.__file__)
    assert ('local', str(tmp_path)) in calls
    assert ('global',) in calls
    assert ('register', str(tmp_path)) in calls


def test_run_cli_skips_optional_steps_when_prepared_args_disable_them(
    monkeypatch,
    tmp_path,
) -> None:
    calls = []

    monkeypatch.setattr(
        module,
        'prepare_cli_args',
        lambda _ctx, **_kwargs: SimpleNamespace(
            global_prune=False,
            skip_maintenance_register=True,
        ),
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_configure_local', lambda root: calls.append(('local', root)))
    monkeypatch.setattr(module, '_configure_global', lambda: calls.append(('global',)))
    monkeypatch.setattr(module, '_register_maintenance', lambda root: calls.append(('register', root)))
||||||| cdf0a5b61
=======
    monkeypatch.setattr(
        module, '_register_maintenance', lambda root: calls.append(('register', root))
    )

    code = module.run_cli(
        ctx=ctx,
        global_prune=False,
        skip_maintenance_register=True,
        config_path='config.toml',
        config_section='tools.git_setup',
        log_json=True,
    )

    assert code == 0
    assert calls[0][0] == 'prepare'
    assert calls[0][1] is ctx
    assert calls[0][2]['config_path'] == 'config.toml'
    assert calls[0][2]['config_section'] == 'tools.git_setup'
    assert calls[0][2]['log_json'] is True
    assert calls[0][2]['script_path'] == module.Path(module.__file__)
    assert ('local', str(tmp_path)) in calls
    assert ('global',) in calls
    assert ('register', str(tmp_path)) in calls


def test_run_cli_skips_optional_steps_when_prepared_args_disable_them(
    monkeypatch,
    tmp_path,
) -> None:
    calls = []

    monkeypatch.setattr(
        module,
        'prepare_cli_args',
        lambda _ctx, **_kwargs: SimpleNamespace(
            global_prune=False,
            skip_maintenance_register=True,
        ),
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_configure_local', lambda root: calls.append(('local', root)))
    monkeypatch.setattr(module, '_configure_global', lambda: calls.append(('global',)))
    monkeypatch.setattr(
        module, '_register_maintenance', lambda root: calls.append(('register', root))
    )
>>>>>>> dev

    code = module.run_cli(
        ctx=object(),
        global_prune=True,
        skip_maintenance_register=False,
    )

    assert code == 0
    assert calls == [('local', str(tmp_path))]


def test_main_delegates_to_run_app(monkeypatch) -> None:
    monkeypatch.setattr(module, 'run_app', lambda app: 9)

    assert module.main() == 9
