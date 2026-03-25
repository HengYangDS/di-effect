"""Tests for DataHub integration example constants."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from examples.governance_and_quality._datahub_integration import constants

# ============================================================================
# Tests
# ============================================================================


def test_default_url_uses_localhost(monkeypatch):
    monkeypatch.delenv(constants.ENV_URL, raising=False)

    reloaded = importlib.reload(constants)

    assert reloaded.DEFAULT_URL == 'http://localhost:8086'
