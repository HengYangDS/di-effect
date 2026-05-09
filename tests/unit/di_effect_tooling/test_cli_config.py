"""Tests for di_effect_tooling.cli.runtime_support.config."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.runtime_support.config as module
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _invoke_prepare_cli_args_without_script_path() -> object:
    """Invoke prepare_cli_args with the implicit callsite script-path default."""
    return module.prepare_cli_args(
        object(),
        config_path='demo.toml',
        config_section='reports.demo',
        log_json=False,
        output=Path('var/default.json'),
    )


# ============================================================================
# Tests
# ============================================================================


def test_prepare_cli_args_builds_namespace_and_applies_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = {}

    def _fake_configure_logging(log_json: object) -> None:  # noqa: ANN001
        captured['log_json'] = log_json

    def _fake_apply_config(ctx_value: object, args: object, **kwargs: object) -> object:  # noqa: ANN001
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


def test_prepare_cli_args_defaults_script_path_to_callsite_module(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = {}

    monkeypatch.setattr(module, 'configure_logging', lambda *_args, **_kwargs: None)

    def _fake_apply_config(ctx_value: object, args: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['ctx'] = ctx_value
        captured['args'] = args
        captured['kwargs'] = dict(kwargs)
        return {}

    monkeypatch.setattr(module, 'apply_config', _fake_apply_config)

    args = _invoke_prepare_cli_args_without_script_path()

    assert args.output == Path('var/default.json')
    assert captured['kwargs']['script_path'] == Path(__file__)


def test_prepare_cli_args_can_capture_applied_sources(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fake_apply_config(*_args: object, **_kwargs: object) -> object:  # noqa: ANN002, ANN003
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


def test_apply_config_uses_resolved_env_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = {}
    args = TestNamespace(limit=3)

    monkeypatch.setattr(
        module,
        'resolve_env_prefix',
        lambda *_args, **_kwargs: 'DI_EFFECT_RUN_POLICY_',
    )

    def _fake_env_overrides(prefix: object, keys: object, **_kwargs: object) -> object:  # noqa: ANN001
        seen['prefix'] = prefix
        seen['keys'] = list(keys)
        return {'limit': 7}

    monkeypatch.setattr(module, 'env_overrides', _fake_env_overrides)

    applied = module.apply_config(
        None,
        args,
        config_path=None,
        config_section=None,
        script_path=Path('packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py'),
    )

    assert seen['prefix'] == 'DI_EFFECT_RUN_POLICY_'
    assert seen['keys'] == ['limit']
    assert args.limit == 7
    assert applied == {'limit': 'env'}


def test_param_uses_default_detects_click_parameter_sources() -> None:
    if module.ParameterSource is None:
        assert module.param_uses_default(None, 'output') is True
        return

    class _Context:
        def __init__(self, source: object) -> None:  # noqa: ANN001
            self._source = source

        def get_parameter_source(self, _key: str) -> object:  # noqa: ANN001
            return self._source

    assert module.param_uses_default(_Context(module.ParameterSource.DEFAULT), 'output') is True
    assert (
        module.param_uses_default(_Context(module.ParameterSource.COMMANDLINE), 'output') is False
    )


def test_resolve_cli_path_normalizes_relative_input(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)

    assert module.resolve_cli_path(None) is None
    assert module.resolve_cli_path('var/out.json') == (tmp_path / 'var' / 'out.json').resolve()


def test_resolve_env_prefix_prefers_profile_env_declaration() -> None:
    assert (
        module.resolve_env_prefix(
            Path('packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py')
        )
        == 'DI_EFFECT_RUN_POLICY_'
    )


def test_resolve_env_prefix_uses_action_profile_declaration() -> None:
    assert (
        module.resolve_env_prefix(
            Path(
                'packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/'
                'snapshots/daily/defaults.py'
            )
        )
        == 'DI_EFFECT_RUN_DAILY_SNAPSHOTS_'
    )


def test_resolve_env_prefix_falls_back_to_path_slug() -> None:
    assert (
        module.resolve_env_prefix(
            Path('packages/di-effect-tooling/src/di_effect_tooling/repo/ci/cli/templates.py')
        )
        == 'DI_EFFECT_TEMPLATES_'
    )
