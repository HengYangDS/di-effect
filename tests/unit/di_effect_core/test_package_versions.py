"""Tests that the root version file drives every package version and dependency floor."""

# ============================================================================
# Imports
# ============================================================================

import re
import tomllib
from importlib import metadata
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

ROOT = repository_root()
VERSION_FILE = ROOT / "VERSION"
VERSION = VERSION_FILE.read_text(encoding="utf-8").strip()
FLOOR = f">={VERSION}"
MANIFESTS = {
    path.parent.name: path for path in sorted((ROOT / "packages").glob("*/pyproject.toml"))
}
PACKAGES = sorted(MANIFESTS)
VERSIONED_MANIFESTS = [ROOT / "pyproject.toml", *MANIFESTS.values()]

# ============================================================================
# Private Helpers
# ============================================================================


def _manifest(package: str) -> dict[str, object]:
    """Return the parsed manifest of one repository package."""
    return tomllib.loads(MANIFESTS[package].read_text(encoding="utf-8"))


def _repository_floors(package: str, requirements: list[str]) -> dict[str, str]:
    """Return the specifier of each requirement on another repository package."""
    floors = {}
    for requirement in map(Requirement, requirements):
        name = canonicalize_name(requirement.name)
        if name in MANIFESTS and name != package:
            floors[str(requirement)] = str(requirement.specifier)
    return floors


# ============================================================================
# Tests
# ============================================================================


def test_version_file_states_one_public_version() -> None:
    assert VERSION_FILE.read_text(encoding="utf-8") == f"{VERSION}\n"
    assert str(Version(VERSION)) == VERSION
    assert PACKAGES


@pytest.mark.parametrize("path", VERSIONED_MANIFESTS, ids=lambda path: path.parent.name)
def test_manifest_reads_its_version_from_the_version_file(path: Path) -> None:
    manifest = tomllib.loads(path.read_text(encoding="utf-8"))
    source = manifest["tool"]["hatch"]["version"]
    match = re.search(source["pattern"], VERSION_FILE.read_text(encoding="utf-8"), re.MULTILINE)

    assert "version" not in manifest["project"]
    assert "version" in manifest["project"]["dynamic"]
    assert (path.parent / source["path"]).resolve() == VERSION_FILE
    assert match is not None
    assert match.group("version") == VERSION


@pytest.mark.parametrize("package", PACKAGES)
def test_manifest_rebuilds_when_the_version_file_changes(package: str) -> None:
    cache_keys = _manifest(package)["tool"]["uv"]["cache-keys"]
    watched = {(MANIFESTS[package].parent / key["file"]).resolve() for key in cache_keys}

    assert watched == {MANIFESTS[package], VERSION_FILE}


@pytest.mark.parametrize("package", PACKAGES)
def test_manifest_floors_on_repository_packages_equal_the_version(package: str) -> None:
    project = _manifest(package)["project"]
    requirements = [*project["dependencies"]]
    for extra in project.get("optional-dependencies", {}).values():
        requirements.extend(extra)
    floors = _repository_floors(package, requirements)

    assert set(floors.values()) <= {FLOOR}, floors


@pytest.mark.parametrize("package", PACKAGES)
def test_built_package_version_equals_the_version_file(package: str) -> None:
    assert metadata.version(package) == VERSION


@pytest.mark.parametrize("package", PACKAGES)
def test_built_package_floors_equal_the_version_file(package: str) -> None:
    floors = _repository_floors(package, metadata.requires(package) or [])

    assert set(floors.values()) <= {FLOOR}, floors


def test_floors_between_repository_packages_are_found() -> None:
    declared = [_manifest(package)["project"]["dependencies"] for package in PACKAGES]
    built = [metadata.requires(package) or [] for package in PACKAGES]

    assert any(map(_repository_floors, PACKAGES, declared))
    assert any(map(_repository_floors, PACKAGES, built))
