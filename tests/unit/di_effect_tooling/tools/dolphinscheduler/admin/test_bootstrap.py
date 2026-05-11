"""Tests for DolphinScheduler admin bootstrap command."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.tools.dolphinscheduler.admin.bootstrap as bootstrap

# ============================================================================
# Tests
# ============================================================================


def test_help_uses_command_plane_name(capsys: pytest.CaptureFixture[str]) -> None:
    result = bootstrap.main(
        ['--help'],
        command_name='di-effect tools dolphinscheduler bootstrap-admin',
    )

    assert result == 0
    output = capsys.readouterr().out
    assert 'Usage: di-effect tools dolphinscheduler bootstrap-admin' in output


def test_unsupported_args_fail(capsys: pytest.CaptureFixture[str]) -> None:
    result = bootstrap.main(['unexpected'])

    assert result == 2
    assert 'Unsupported argument(s): unexpected' in capsys.readouterr().err
