"""Tests for scripts.run.run_vale."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.run import run_vale

# ============================================================================
# Tests
# ============================================================================


def test_run_reports_install_hint_with_shared_env_var(monkeypatch, tmp_path: Path):
    lines = []
    monkeypatch.setattr(run_vale, 'apply_cli_options', lambda *args, **kwargs: None)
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
