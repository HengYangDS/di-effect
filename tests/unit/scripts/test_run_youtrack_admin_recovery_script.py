"""Tests for scripts.run.run_youtrack_admin_recovery."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import pytest

from scripts.run import run_youtrack_admin_recovery as module

# ============================================================================
# Tests
# ============================================================================


def test_run_recovery_converts_parameter_error(monkeypatch) -> None:
    args = SimpleNamespace()

    def _raise_parameter_error(_args):  # noqa: ANN001
        raise module.recovery_module.ParameterError('timeout-seconds must be >= 1')

    monkeypatch.setattr(module.recovery_module, 'run', _raise_parameter_error)

    with pytest.raises(module.typer.BadParameter, match='timeout-seconds must be >= 1'):
        module._run_recovery(args)
