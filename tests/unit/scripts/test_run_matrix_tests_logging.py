"""Tests for matrix runner logging helpers."""

# ============================================================================
# Imports
# ============================================================================

from io import StringIO
from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_matrix_tests

# ============================================================================
# Tests
# ============================================================================


def test_append_log_message_writes_stdout_file_and_evidence(
    capsys,
    tmp_path: Path,
):
    evidence = SimpleNamespace(log_handle=StringIO())
    log_path = tmp_path / 'matrix.log'

    run_matrix_tests.runner_helpers._append_log_message(  # noqa: SLF001
        log_path,
        'hello\n',
        evidence=evidence,
    )

    assert log_path.read_text(encoding='utf-8') == 'hello\n'
    assert evidence.log_handle.getvalue() == 'hello\n'
    assert capsys.readouterr().out == 'hello\n'


def test_run_timed_probe_logs_oserror(monkeypatch, tmp_path: Path):
    evidence = SimpleNamespace(log_handle=StringIO())
    log_path = tmp_path / 'probe.log'

    def _raise_oserror(*args, **kwargs):
        del args, kwargs
        raise OSError('missing executable')

    monkeypatch.setattr(run_matrix_tests.runner_helpers, 'run_timed_command', _raise_oserror)

    result = run_matrix_tests.runner_helpers._run_timed_probe(  # noqa: SLF001
        ['python', '--version'],
        env={},
        cwd=tmp_path,
        log_path=log_path,
        error_prefix='probe failed',
        evidence=evidence,
    )

    assert result is None
    content = log_path.read_text(encoding='utf-8')
    assert 'probe failed: missing executable' in content
    assert 'probe failed: missing executable' in evidence.log_handle.getvalue()
