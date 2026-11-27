"""Shared doctor command test helpers."""

# ============================================================================
# Imports
# ============================================================================

import os

import pytest

# ============================================================================
# Private Helpers
# ============================================================================


class _GraphStub:
    def __init__(self, *, json_payload: object, mermaid_payload: object) -> None:
        self._json_payload = json_payload
        self._mermaid_payload = mermaid_payload

    def to_json(self, *, include_lazy: object = True) -> object:
        if callable(self._json_payload):
            return self._json_payload(include_lazy)
        return self._json_payload

    def to_mermaid(self, *, include_lazy: object = True) -> object:
        if callable(self._mermaid_payload):
            return self._mermaid_payload(include_lazy)
        return self._mermaid_payload


class _GraphInjector:
    def __init__(self, *, diagnostics: object, dependency_graph: object) -> None:
        self._diagnostics = diagnostics
        self.dependency_graph = dependency_graph

    def diagnostics(self) -> object:
        return self._diagnostics


def _clear_test_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in list(os.environ):
        if key.startswith("DI_EFFECT_TEST_"):
            monkeypatch.delenv(key, raising=False)
