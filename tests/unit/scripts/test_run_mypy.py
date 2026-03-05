"""Tests for scripts.run.run_mypy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.run import run_mypy

# ============================================================================
# Tests
# ============================================================================


def test_typed_ast_fallback_target_upgrades_legacy_versions():
    assert run_mypy._typed_ast_fallback_target((3, 6)) == (3, 8)  # noqa: SLF001
    assert run_mypy._typed_ast_fallback_target((3, 7)) == (3, 8)  # noqa: SLF001
    assert run_mypy._typed_ast_fallback_target((3, 8)) == (3, 8)  # noqa: SLF001


def test_run_mypy_includes_python_version_flag(monkeypatch, tmp_path: Path):
    captured = {}

    def _fake_run(command, cwd=None, env=None):  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['env'] = dict(env or {})

        class _Result:
            returncode = 0

        return _Result()

    monkeypatch.setattr(run_mypy, 'run_command', _fake_run)
    code = run_mypy._run_mypy(  # noqa: SLF001
        tmp_path,
        {'PYTHONPATH': '/workspace'},
        Path('/usr/local/bin/python'),
        ['packages/demo.py'],
        use_daemon=False,
        python_version=(3, 8),
    )
    assert code == 0
    assert captured['command'] == [
        '/usr/local/bin/python',
        '-m',
        'mypy',
        '--python-version',
        '3.8',
        'packages/demo.py',
    ]
