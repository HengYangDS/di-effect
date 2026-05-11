"""Tests for the docs auto-block script wrapper."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import NoReturn

import pytest
from typer.testing import CliRunner

import di_effect_tooling.docs.automation.auto_blocks.__main__ as auto_blocks_main
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines
from tests.unit.di_effect_tooling.support.reporting import capture_message_file_sink

# ============================================================================
# Tests
# ============================================================================


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}
    ctx = TestNamespace()

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:
        calls['ctx'] = ctx_value
        calls['kwargs'] = dict(kwargs)
        return TestNamespace(**kwargs)

    def _fake_run(args: object) -> int:
        calls['args'] = args
        return 17

    monkeypatch.setattr(auto_blocks_main, 'prepare_cli_args', _fake_prepare_cli_args, raising=False)
    monkeypatch.setattr(auto_blocks_main, '_run', _fake_run)

    code = auto_blocks_main.run(
        ctx=ctx,
        governance_config='policy.toml',
        check=True,
        block_id='status_metrics',
        config_path='tooling.toml',
        config_section='di_effect_tooling.docs.automation.auto_blocks',
        log_json=True,
    )

    assert code == 17
    assert calls['ctx'] is ctx
    assert calls['kwargs']['config'] == 'policy.toml'
    assert calls['kwargs']['check'] is True
    assert calls['kwargs']['block_id'] == 'status_metrics'
    assert calls['kwargs']['config_path'] == 'tooling.toml'
    assert calls['kwargs']['config_section'] == 'di_effect_tooling.docs.automation.auto_blocks'
    assert calls['kwargs']['log_json'] is True
    assert calls['kwargs']['script_path'] == Path(auto_blocks_main.__file__)
    assert calls['args'].config == 'policy.toml'


def test_run_emits_runtime_messages(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}

    monkeypatch.setattr(auto_blocks_main, 'repo_root', lambda: Path('/repo'))
    monkeypatch.setattr(
        auto_blocks_main.auto_blocks_control,
        'resolve_governance_path',
        lambda root, config_value: Path('/repo/.config/tooling/docs/governance.toml'),
    )
    monkeypatch.setattr(
        auto_blocks_main.auto_blocks_control,
        'load_governance_policy',
        lambda path: {'auto_blocks': {'status_metrics': {'doc_path': 'docs/report.md'}}},
    )
    monkeypatch.setattr(
        auto_blocks_main.auto_blocks_control,
        'select_auto_blocks',
        lambda policy, block_id: [('status_metrics', Path('docs/report.md'))],
    )

    def _fake_process(
        root: object, policy: object, auto_blocks: object, *, check: object
    ) -> object:
        calls['root'] = root
        calls['policy'] = policy
        calls['auto_blocks'] = list(auto_blocks)
        calls['check'] = check
        return {
            'drift': [],
            'exit_code': 0,
            'messages': ['Auto blocks up to date.'],
            'updated': [],
        }

    monkeypatch.setattr(auto_blocks_main.auto_blocks_control, 'process_auto_blocks', _fake_process)
    messages = capture_emit_lines(monkeypatch, auto_blocks_main)

    code = auto_blocks_main._run(  # noqa: SLF001
        TestNamespace(
            config='policy.toml',
            block_id='status_metrics',
            check=True,
        )
    )

    assert code == 0
    assert calls == {
        'root': Path('/repo'),
        'policy': {'auto_blocks': {'status_metrics': {'doc_path': 'docs/report.md'}}},
        'auto_blocks': [('status_metrics', Path('docs/report.md'))],
        'check': True,
    }
    assert messages == ['Auto blocks up to date.']


def test_run_emits_error_when_governance_config_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    events, emit = capture_message_file_sink()

    monkeypatch.setattr(auto_blocks_main, 'repo_root', lambda: Path('/repo'))

    def _raise_missing(_root: object, _config_value: object) -> NoReturn:
        raise ValueError('Governance config not found: /repo/policy.toml')

    monkeypatch.setattr(
        auto_blocks_main.auto_blocks_control,
        'resolve_governance_path',
        _raise_missing,
    )
    monkeypatch.setattr(auto_blocks_main, 'emit_line', emit)

    code = auto_blocks_main._run(  # noqa: SLF001
        TestNamespace(config='policy.toml', block_id=None, check=False)
    )

    assert code == 2
    assert events == [('Governance config not found: /repo/policy.toml', sys.stderr)]


def test_cli_defaults_governance_config_to_runtime_default(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def _fake_run(args: object) -> int:
        captured['config'] = args.config
        return 0

    monkeypatch.setattr(auto_blocks_main, '_run', _fake_run)
    monkeypatch.setattr(
        auto_blocks_main,
        'prepare_cli_args',
        lambda _ctx, **kwargs: TestNamespace(**kwargs),
        raising=False,
    )

    result = CliRunner().invoke(auto_blocks_main.app, [])

    assert result.exit_code == 0
    assert captured['config'] == str(auto_blocks_main.DEFAULT_GOVERNANCE)
