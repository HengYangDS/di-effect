"""Tests for DataHub payload example constants."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import pytest

import examples.data_platform.governance._datahub_integration.constants as module

# ============================================================================
# Tests
# ============================================================================


def test_default_platform_uses_dolphindb_payload_shape(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(module.ENV_PLATFORM, raising=False)

    reloaded = importlib.reload(module)
    try:
        assert reloaded.DEFAULT_PLATFORM == "dolphindb"
    finally:
        importlib.reload(reloaded)


def test_default_platform_honors_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(module.ENV_PLATFORM, "snowflake")

    reloaded = importlib.reload(module)
    try:
        assert reloaded.DEFAULT_PLATFORM == "snowflake"
    finally:
        monkeypatch.delenv(module.ENV_PLATFORM, raising=False)
        importlib.reload(reloaded)
