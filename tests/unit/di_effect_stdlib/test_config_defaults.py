"""Tests for di_effect_stdlib.config.defaults."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_stdlib.config.defaults as defaults

# ============================================================================
# Tests
# ============================================================================


def test_resolve_default_host_defaults_to_localhost(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(defaults.DEFAULT_HOST_ENV, raising=False)

    assert defaults.resolve_default_host() == "localhost"


def test_resolve_default_host_honors_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(defaults.DEFAULT_HOST_ENV, "example-host")

    assert defaults.resolve_default_host() == "example-host"
