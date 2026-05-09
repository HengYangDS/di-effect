"""Tests for timed process command helpers."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.process.commands.execution.timed as module

# ============================================================================
# Tests
# ============================================================================


def test_run_timed_command_captures_stdout_and_stderr(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}
    ticks = iter((10.0, 12.5))

    def _fake_monotonic() -> float:
        return next(ticks)

    def _fake_run_command(command: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['command'] = list(command)
        captured['kwargs'] = kwargs
        return subprocess.CompletedProcess(command, 0, stdout='out', stderr='err')

    monkeypatch.setattr(module.time, 'monotonic', _fake_monotonic)
    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    result = module.run_timed_command(
        ['python', '-V'],
        cwd=tmp_path,
        env={'DEMO': '1'},
        timeout=3.0,
    )

    assert result.argv == ('python', '-V')
    assert result.returncode == 0
    assert result.stdout == 'out'
    assert result.stderr == 'err'
    assert result.elapsed == 2.5
    assert result.timed_out is False
    assert captured['command'] == ['python', '-V']
    assert captured['kwargs'] == {
        'cwd': tmp_path,
        'env': {'DEMO': '1'},
        'capture_output': True,
        'timeout': 3.0,
        'encoding': None,
        'errors': module.EXTERNAL_TEXT_ERRORS,
    }


def test_run_timed_command_timeout_sets_flag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ticks = iter((20.0, 20.25))

    def _fake_monotonic() -> float:
        return next(ticks)

    def _fake_run_command(command: object, **kwargs: object) -> NoReturn:  # noqa: ANN001
        _ = kwargs
        raise subprocess.TimeoutExpired(
            command,
            timeout=0.01,
            output=b'out\xff',
            stderr=b'err\xff',
        )

    monkeypatch.setattr(module.time, 'monotonic', _fake_monotonic)
    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    result = module.run_timed_command(
        ['python', '-c', 'pass'],
        timeout=0.01,
    )

    assert result.argv == ('python', '-c', 'pass')
    assert result.returncode == 124
    assert result.stdout == 'out\ufffd'
    assert result.stderr == 'err\ufffd'
    assert result.elapsed == 0.25
    assert result.timed_out is True
