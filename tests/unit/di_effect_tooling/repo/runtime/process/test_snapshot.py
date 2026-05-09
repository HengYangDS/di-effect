"""Tests for di_effect_tooling.repo.runtime.process.snapshot."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.runtime.process.snapshot as module
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_list_process_snapshot_parses_pid_and_command_lines() -> None:
    result = module.list_process_snapshot(
        command_runner=lambda *_args, **_kwargs: command_result(
            stdout=' 101 /bin/zsh\n202 di-effect control-plane watch\n'
        )
    )

    assert result == [
        (101, '/bin/zsh'),
        (202, 'di-effect control-plane watch'),
    ]


def test_list_process_snapshot_skips_invalid_rows() -> None:
    result = module.list_process_snapshot(
        command_runner=lambda *_args, **_kwargs: command_result(
            stdout='not-a-pid row\n303 valid-command\n'
        )
    )

    assert result == [(303, 'valid-command')]


def test_resolve_process_cwd_parses_lsof_output_for_non_procfs_hosts() -> None:
    resolved = module.resolve_process_cwd(
        999999,
        command_runner=lambda *_args, **_kwargs: command_result(
            stdout='COMMAND   PID USER   FD   TYPE DEVICE SIZE/OFF NODE NAME\n'
            'python 999999 user  cwd    DIR    1,4      256    1 /tmp/demo checkout\n'
        ),
    )

    assert resolved == Path('/tmp/demo checkout')


def test_resolve_process_cwd_returns_none_when_probe_fails() -> None:
    resolved = module.resolve_process_cwd(
        999999,
        command_runner=lambda *_args, **_kwargs: command_result(returncode=1),
    )

    assert resolved is None


def test_resolve_process_start_marker_parses_ps_lstart_output() -> None:
    marker = module.resolve_process_start_marker(
        202,
        command_runner=lambda *_args, **_kwargs: command_result(
            stdout='Tue Apr 28  10:05:00 2026\n'
        ),
    )

    assert marker == 'Tue Apr 28 10:05:00 2026'


def test_resolve_process_start_marker_returns_none_when_probe_fails() -> None:
    marker = module.resolve_process_start_marker(
        202,
        command_runner=lambda *_args, **_kwargs: command_result(returncode=1),
    )

    assert marker is None
