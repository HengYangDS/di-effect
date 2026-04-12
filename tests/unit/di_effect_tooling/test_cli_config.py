"""Tests for di_effect_tooling.cli.config."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.config as module

# ============================================================================
# Tests
# ============================================================================


def test_prepare_cli_args_builds_namespace_and_applies_config(monkeypatch) -> None:
    captured = {}

    def _fake_configure_logging(log_json):  # noqa: ANN001
        captured['log_json'] = log_json

    def _fake_apply_config(ctx_value, args, **kwargs):  # noqa: ANN001
        captured['ctx'] = ctx_value
        captured['args'] = args
        captured['kwargs'] = dict(kwargs)
        args.output = Path('var/out.json')
        return {'output': 'file'}

    monkeypatch.setattr(module, 'configure_logging', _fake_configure_logging)
    monkeypatch.setattr(module, 'apply_config', _fake_apply_config)

    args = module.prepare_cli_args(
        object(),
        config_path='demo.toml',
        config_section='reports.demo',
        log_json=True,
        script_path=Path('/tmp/demo.py'),
        output=Path('var/default.json'),
        limit=3,
    )

    assert args.output == Path('var/out.json')
    assert args.limit == 3
    assert captured['log_json'] is True
    assert captured['kwargs']['config_path'] == 'demo.toml'
    assert captured['kwargs']['config_section'] == 'reports.demo'
    assert captured['kwargs']['script_path'] == Path('/tmp/demo.py')


def test_prepare_cli_args_can_capture_applied_sources(monkeypatch) -> None:
    def _fake_apply_config(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return {'output': 'file', 'limit': 'env'}

    monkeypatch.setattr(module, 'configure_logging', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(module, 'apply_config', _fake_apply_config)

    args = module.prepare_cli_args(
        object(),
        config_path='demo.toml',
        config_section='reports.demo',
        log_json=False,
        script_path=Path('/tmp/demo.py'),
        applied_attr='applied_sources',
        output=Path('var/default.json'),
        limit=3,
    )

    assert args.applied_sources == {'output': 'file', 'limit': 'env'}



def test_resolve_cli_path_normalizes_relative_input(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)

    assert module.resolve_cli_path(None) is None
    assert module.resolve_cli_path('var/out.json') == (tmp_path / 'var' / 'out.json').resolve()
