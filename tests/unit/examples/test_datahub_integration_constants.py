"""Tests for DataHub integration example constants."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from examples.governance_and_quality._datahub_integration import constants as module

# ============================================================================
# Tests
# ============================================================================


def test_default_url_uses_localhost_host_port(monkeypatch):
    monkeypatch.delenv(module.ENV_URL, raising=False)

    reloaded = importlib.reload(module)
    try:
        assert reloaded.DEFAULT_URL == 'http://localhost:8086'
    finally:
        importlib.reload(reloaded)


def test_default_url_honors_env_override(monkeypatch):
    monkeypatch.setenv(module.ENV_URL, 'http://catalog.example:9000')

    reloaded = importlib.reload(module)
    try:
        assert reloaded.DEFAULT_URL == 'http://catalog.example:9000'
    finally:
        monkeypatch.delenv(module.ENV_URL, raising=False)
        importlib.reload(reloaded)
