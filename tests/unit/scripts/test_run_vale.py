"""Tests for scripts.run.run_vale."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_vale


def _passthrough_prepare_cli_args(_ctx, **kwargs):
    payload = {
        key: value
        for key, value in kwargs.items()
        if key not in {'config_path', 'config_section', 'log_json', 'script_path'}
    }
    return SimpleNamespace(**payload)


# ============================================================================
# Tests
# ============================================================================


def test_run_reports_install_hint_with_shared_env_var(monkeypatch, tmp_path: Path):
    lines = []
    monkeypatch.setattr(run_vale, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(run_vale, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_vale, 'resolve_vale_bin', lambda: None)
    monkeypatch.setattr(run_vale, 'emit_line', lines.append)

    exit_code = run_vale.run(
        ctx=None,
        paths=[],
        config=str(run_vale.DEFAULT_CONFIG),
        baseline=str(run_vale.DEFAULT_BASELINE),
        refresh_baseline=False,
        include_ssot=True,
        changed_only=False,
        base=None,
        head=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 1
    assert lines == [
        'Vale CLI not found. Install via your package manager or release archive, '
        'or set {0}.'.format(run_vale.VALE_BIN_ENV)
    ]


def test_run_treats_missing_default_baseline_as_empty_set(monkeypatch, tmp_path: Path):
    lines = []
    monkeypatch.setattr(run_vale, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(run_vale, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_vale, 'resolve_vale_bin', lambda: tmp_path / 'vale')
    monkeypatch.setattr(
        run_vale, '_collect_targets', lambda *_args, **_kwargs: [tmp_path / 'docs.md']
    )
    monkeypatch.setattr(
        run_vale,
        '_run_vale',
        lambda *_args, **_kwargs: (
            1,
            [{'path': 'docs.md', 'line': 4, 'check': 'Demo.Rule', 'message': 'Sample'}],
        ),
    )
    monkeypatch.setattr(run_vale, 'emit_line', lines.append)

    exit_code = run_vale.run(
        ctx=None,
        paths=[],
        config=str(run_vale.DEFAULT_CONFIG),
        baseline=str(run_vale.DEFAULT_BASELINE),
        refresh_baseline=False,
        include_ssot=True,
        changed_only=False,
        base=None,
        head=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 1
    assert not any('not found' in line for line in lines)
    assert 'Vale findings not in baseline:' in lines


def test_run_fails_when_custom_baseline_is_missing(monkeypatch, tmp_path: Path):
    lines = []
    baseline_path = (tmp_path / 'var' / 'custom' / 'vale-baseline.json').resolve()
    monkeypatch.setattr(run_vale, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(run_vale, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_vale, 'resolve_vale_bin', lambda: tmp_path / 'vale')
    monkeypatch.setattr(
        run_vale, '_collect_targets', lambda *_args, **_kwargs: [tmp_path / 'docs.md']
    )
    monkeypatch.setattr(run_vale, '_run_vale', lambda *_args, **_kwargs: (0, []))
    monkeypatch.setattr(run_vale, 'emit_line', lines.append)

    exit_code = run_vale.run(
        ctx=None,
        paths=[],
        config=str(run_vale.DEFAULT_CONFIG),
        baseline='var/custom/vale-baseline.json',
        refresh_baseline=False,
        include_ssot=True,
        changed_only=False,
        base=None,
        head=None,
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 1
    assert lines == [f'Vale baseline {baseline_path.as_posix()} not found.']


def test_write_baseline_uses_lf_line_endings(tmp_path: Path):
    baseline_path = tmp_path / 'vale-baseline.json'

    run_vale._write_baseline(  # noqa: SLF001
        baseline_path,
        [{'path': 'docs.md', 'line': 4, 'check': 'Demo.Rule', 'message': 'Sample'}],
    )

    raw = baseline_path.read_bytes()

    assert b'\r\n' not in raw
