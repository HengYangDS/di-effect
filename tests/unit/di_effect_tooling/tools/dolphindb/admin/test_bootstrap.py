"""Tests for DolphinDB admin bootstrap command."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.tools.dolphindb.admin.bootstrap as bootstrap
from tests.unit.di_effect_tooling.support.reporting import capture_emit_calls

# ============================================================================
# Tests
# ============================================================================


def test_help_uses_command_plane_name(capsys: pytest.CaptureFixture[str]) -> None:
    result = bootstrap.main(['--help'], command_name='di-effect tools dolphindb bootstrap-admin')

    assert result == 0
    output = capsys.readouterr().out
    assert 'Usage: di-effect tools dolphindb bootstrap-admin' in output


def test_bootstrap_action_token_is_optional(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bootstrap, '_try_login', lambda *_args: True)
    monkeypatch.setattr(bootstrap, 'require_env', lambda _key: 'value')
    monkeypatch.setattr(bootstrap, 'get_env', lambda _key, default='': default)
    messages = capture_emit_calls(monkeypatch, bootstrap)

    result = bootstrap.main(['bootstrap-admin'])

    assert result == 0
    assert messages == [(('DolphinDB admin password already set.',), {})]
