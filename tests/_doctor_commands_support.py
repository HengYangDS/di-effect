"""Shared doctor command test helpers."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

import pytest

from di_effect_tooling.repo.host_env.contract import HostEnvContract
from di_effect_tooling.repo.host_env.runtime.status import HostEnvStatus

# ============================================================================
# Private Helpers
# ============================================================================


class _GraphStub:
    def __init__(self, *, json_payload: object, mermaid_payload: object) -> None:
        self._json_payload = json_payload
        self._mermaid_payload = mermaid_payload

    def to_json(self, include_lazy: object = True) -> object:
        if callable(self._json_payload):
            return self._json_payload(include_lazy)
        return self._json_payload

    def to_mermaid(self, include_lazy: object = True) -> object:
        if callable(self._mermaid_payload):
            return self._mermaid_payload(include_lazy)
        return self._mermaid_payload


class _GraphInjector:
    def __init__(self, *, diagnostics: object, dependency_graph: object) -> None:
        self._diagnostics = diagnostics
        self.dependency_graph = dependency_graph

    def diagnostics(self) -> object:
        return self._diagnostics


def _host_env_status(root: Path) -> HostEnvStatus:
    contract = HostEnvContract(
        root=root,
        policy_path=root / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        manager='pixi',
        workspace_name='di-effect',
        env_name='di-effect',
        python_version='3.12',
        manifest_path=root / 'pixi.toml',
        lock_path=root / 'pixi.lock',
        requirements_group='dev',
        forbidden_local_env_paths=(),
    )
    return HostEnvStatus(
        contract=contract,
        manager='pixi',
        ready=True,
        env_exists=True,
        python_path='/.pixi/envs/di-effect/bin/python',
        python_version='3.12.8',
        requirements_path=str(root / '.config' / 'requirements' / 'requirements-dev.lock'),
        requirements_synced=True,
        sync_proof_path=str(root / '.state' / 'host-env' / 'dev.json'),
        requirements_hash='abc123',
        command_path=str(root / '.pixi' / 'envs' / 'di-effect' / 'bin' / 'di-effect'),
        command_ready=True,
        issues=(),
    )


def _clear_test_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in list(os.environ):
        if key.startswith('DI_EFFECT_TEST_'):
            monkeypatch.delenv(key, raising=False)
