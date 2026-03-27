"""Tests for scripts.run.run_ide_apply."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_ide_apply

# ============================================================================
# Tests
# ============================================================================


def test_run_ide_apply_builds_check_command(monkeypatch, tmp_path: Path):
    captured = {}

    def _fake_run(label, command, cwd=None):  # noqa: ANN001
        captured['label'] = label
        captured['command'] = list(command)
        captured['cwd'] = cwd
        return 0

    monkeypatch.setattr(run_ide_apply, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ide_apply, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(run_ide_apply.sys, 'executable', '/usr/bin/python')

    code = run_ide_apply._run(  # noqa: SLF001
        SimpleNamespace(
            check=True,
            ide_dir='.idea',
            ruff_mode=None,
            ruff_path=None,
            mypy_path=None,
            run_on_save=False,
            no_run_on_save=False,
        )
    )

    assert code == 0
    assert captured['label'] == 'Applying IDE settings template'
    assert captured['cwd'] == tmp_path
    assert captured['command'] == [
        '/usr/bin/python',
        'scripts/sync/sync_ide_settings.py',
        '--ide-dir',
        '.idea',
        '--check',
    ]


def test_run_ide_apply_rejects_conflicting_run_on_save_flags(monkeypatch, tmp_path: Path):
    captured = []

    monkeypatch.setattr(run_ide_apply, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ide_apply, 'emit_line', lambda *parts, **kwargs: captured.append(parts))

    code = run_ide_apply._run(  # noqa: SLF001
        SimpleNamespace(
            check=False,
            ide_dir='.idea',
            ruff_mode=None,
            ruff_path=None,
            mypy_path=None,
            run_on_save=True,
            no_run_on_save=True,
        )
    )

    assert code == 2
    assert captured
    assert 'Cannot set both --run-on-save and --no-run-on-save.' in captured[0][0]
