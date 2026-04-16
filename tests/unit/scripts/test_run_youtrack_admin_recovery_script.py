"""Tests for scripts.run.run_youtrack_admin_recovery."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from scripts.run import run_youtrack_admin_recovery as module

# ============================================================================
# Tests
# ============================================================================


def test_run_recovery_rejects_invalid_timeout(monkeypatch) -> None:
    monkeypatch.setattr(module, '_apply_cli_options', lambda *_args, **_kwargs: None)

    with pytest.raises(module.typer.BadParameter, match='timeout-seconds must be >= 1'):
        module.run(None, timeout_seconds=0)


def test_run_recovery_rejects_empty_target_login(monkeypatch) -> None:
    monkeypatch.setattr(module, '_apply_cli_options', lambda *_args, **_kwargs: None)

    with pytest.raises(module.typer.BadParameter, match='target-login must not be empty'):
        module.run(None, target_login='   ', timeout_seconds=8)
