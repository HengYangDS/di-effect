"""Tests for the build hook that derives the version floors between the workspace packages."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Protocol

import pytest

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

HOOK = repository_root() / "packages" / "di-effect-core" / "hatch_build.py"
ROOT_MANIFEST = """
[tool.uv.workspace]
members = ["packages/*"]
exclude = ["packages/excluded"]

[tool.uv.sources]
alpha = { workspace = true }
beta = { workspace = true }
outside = { path = "../outside" }
"""

# ============================================================================
# Private Helpers
# ============================================================================


class _Hook(Protocol):
    def update(self, metadata: dict) -> None: ...


class _MetadataHookInterface:
    """The constructor of hatchling's interface, which the build environment provides."""

    def __init__(self, root: str, config: dict) -> None:
        self.root = root
        self.config = config


def _hook(monkeypatch: pytest.MonkeyPatch, package: Path) -> _Hook:
    interface = ModuleType("hatchling.metadata.plugin.interface")
    interface.MetadataHookInterface = _MetadataHookInterface  # ty: ignore[unresolved-attribute]
    for name in ("hatchling", "hatchling.metadata", "hatchling.metadata.plugin"):
        monkeypatch.setitem(sys.modules, name, ModuleType(name))
    monkeypatch.setitem(sys.modules, interface.__name__, interface)
    spec = importlib.util.spec_from_file_location("hatch_build_under_test", HOOK)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.CustomMetadataHook(str(package), {})


def _package(tmp_path: Path, relative: str = "packages/beta") -> Path:
    (tmp_path / "pyproject.toml").write_text(ROOT_MANIFEST, encoding="utf-8")
    package = tmp_path / relative
    package.mkdir(parents=True)
    return package


# ============================================================================
# Tests
# ============================================================================


def test_workspace_requirements_are_floored_at_the_version(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    hook = _hook(monkeypatch, _package(tmp_path))
    metadata = {
        "name": "beta",
        "version": "1.2.3",
        "dependencies": ["alpha", "pyrsistent>=0.20.0,<1.0", "alpha[x]; python_version >= '3.13'"],
        "optional-dependencies": {"x": ["Alpha[y]", "outside"], "all": ["beta[x]"]},
    }

    hook.update(metadata)

    assert metadata["dependencies"] == [
        "alpha>=1.2.3",
        "pyrsistent>=0.20.0,<1.0",
        'alpha[x]>=1.2.3; python_version >= "3.13"',
    ]
    assert metadata["optional-dependencies"] == {
        "x": ["Alpha[y]>=1.2.3", "outside"],
        "all": ["beta[x]"],
    }


def test_a_package_without_requirements_is_left_as_it_is(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    hook = _hook(monkeypatch, _package(tmp_path))
    metadata = {"name": "alpha", "version": "1.2.3"}

    hook.update(metadata)

    assert metadata == {"name": "alpha", "version": "1.2.3"}


@pytest.mark.parametrize("requirement", ["alpha>=0.1", "alpha @ file:///alpha"])
def test_a_workspace_requirement_with_a_version_is_refused(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, requirement: str
) -> None:
    hook = _hook(monkeypatch, _package(tmp_path))

    with pytest.raises(ValueError, match="sets the version of a workspace requirement"):
        hook.update({"name": "beta", "version": "1.2.3", "dependencies": [requirement]})


@pytest.mark.parametrize("relative", ["other/beta", "packages/excluded"])
def test_a_package_that_is_not_a_workspace_member_is_refused(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, relative: str
) -> None:
    hook = _hook(monkeypatch, _package(tmp_path, relative))

    with pytest.raises(RuntimeError, match="no uv workspace has"):
        hook.update({"name": "beta", "version": "1.2.3", "dependencies": ["alpha"]})
