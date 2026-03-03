"""Tests for di_effect_tooling.process.commands."""

# ============================================================================
# Imports
# ============================================================================

import sys

from di_effect_tooling.process.commands import run_timed_command

# ============================================================================
# Tests
# ============================================================================


def test_run_timed_command_captures_stdout_and_stderr():
    result = run_timed_command(
        [
            sys.executable,
            '-c',
            'import sys; sys.stdout.write("out"); sys.stderr.write("err")',
        ]
    )
    assert result.returncode == 0
    assert result.stdout == 'out'
    assert result.stderr == 'err'
    assert result.elapsed >= 0.0
    assert result.timed_out is False


def test_run_timed_command_timeout_sets_flag():
    result = run_timed_command(
        [
            sys.executable,
            '-c',
            'import time; time.sleep(0.5)',
        ],
        timeout=0.01,
    )
    assert result.returncode == 124
    assert result.timed_out is True
    assert result.elapsed >= 0.0
