"""Tests for the package-owned resource registry CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_cli.resources.catalog.generation.control as control
import di_effect_cli.resources.cli.registry as module

# ============================================================================
# Tests
# ============================================================================


def test_registry_cli_uses_packaged_resource_registry_runner(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}

    def _fake_run_registry(root: Path, request: control.RegistryRequest) -> int:
        captured["call"] = (root, request)
        return 4

    names = sorted(vars(module))
    assert module.run_registry is control.run_registry
    assert names == [
        "Annotated",
        "App",
        "LOCK_DEFAULT",
        "Lock",
        "PACKS_ROOT_DEFAULT",
        "PacksRoot",
        "Parameter",
        "ProjectRoot",
        "REGISTRY_DEFAULT",
        "Registry",
        "RegistryRequest",
        "Release",
        "Sequence",
        "__builtins__",
        "__cached__",
        "__doc__",
        "__file__",
        "__loader__",
        "__name__",
        "__package__",
        "__spec__",
        "app",
        "defaults",
        "main",
        "resolve_root",
        "run",
        "run_cli_app",
        "run_registry",
    ]
    monkeypatch.setattr(module, "run_registry", _fake_run_registry)

    assert module.main(["--check", "--release", "1.0.0", "--project-root", str(tmp_path)]) == 4
    assert captured["call"] == (
        tmp_path,
        control.RegistryRequest(
            packs_root="resources/packs",
            registry="resources/registry/resources.json",
            lock="resources/locks/release.lock.json",
            release="1.0.0",
            check=True,
        ),
    )
