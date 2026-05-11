"""Tests for managed fast-forward CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.branch_promotion.cli.fast_forward_master as module
from di_effect_tooling.repo.branch_promotion.fast_forward import FastForwardSyncResult
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_prepares_cli_args_before_dispatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}
    ctx = object()

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:
        calls['ctx'] = ctx_value
        calls['cli_kwargs'] = kwargs
        return TestNamespace(source=kwargs['source'], target=kwargs['target'], push=kwargs['push'])

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_run(args: object, *, current_root: object) -> int:
        calls['run'] = (args, current_root)
        return 11

    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        source='origin/dev',
        target='origin/main',
        push=False,
        config_path='config.toml',
        config_section='tools.fast_forward',
        log_json=True,
    )

    assert code == 11
    assert calls['ctx'] is ctx
    assert calls['cli_kwargs']['config_path'] == 'config.toml'
    assert calls['cli_kwargs']['config_section'] == 'tools.fast_forward'
    assert calls['cli_kwargs']['log_json'] is True
    assert calls['cli_kwargs']['script_path'] == Path(module.__file__).resolve()
    assert calls['run'][0].source == 'origin/dev'
    assert calls['run'][0].target == 'origin/main'
    assert calls['run'][0].push is False
    assert calls['run'][1] == tmp_path


def test_run_emits_validation_summary_without_push(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        module,
        'fast_forward_managed_branch',
        lambda *args, **kwargs: FastForwardSyncResult(
            source_ref='origin/dev',
            target_ref='origin/main',
            source_sha='source-sha',
            target_sha='target-sha',
            target_branch='main',
            already_aligned=False,
            pushed=False,
        ),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(source='origin/dev', target='origin/main', push=False),
        current_root=tmp_path,
    )

    assert code == 0
    assert messages == [
        'Fetching refs before fast-forward sync...',
        'Resolved fast-forward sync: origin/dev -> origin/main',
        'Fast-forward validated (push disabled).',
    ]


def test_run_reports_runtime_failures(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(
        module,
        'fast_forward_managed_branch',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            RuntimeError('Failed to fetch refs before syncing managed branches: origin unavailable')
        ),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(source=None, target=None, push=True),
        current_root=tmp_path,
    )

    assert code == 1
    assert messages == [
        'Fetching refs before fast-forward sync...',
        'Failed to fetch refs before syncing managed branches: origin unavailable',
    ]
