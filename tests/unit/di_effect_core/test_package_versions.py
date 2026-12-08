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

from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_core.optional.dependencies import optional_dependency_version_spec
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

ROOT = repository_root()
VERSION_FILE = ROOT / "VERSION"
BUILD_HOOK = ROOT / "packages" / "di-effect-core" / "hatch_build.py"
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
def test_manifest_rebuilds_when_an_input_of_its_metadata_changes(package: str) -> None:
    manifest = _manifest(package)
    cache_keys = manifest["tool"]["uv"]["cache-keys"]
    watched = {(MANIFESTS[package].parent / key["file"]).resolve() for key in cache_keys}
    hooks = manifest["tool"]["hatch"]["metadata"]["hooks"]
    hook = MANIFESTS[package].parent / hooks["custom"]["path"]

    assert hook.resolve() == BUILD_HOOK
    assert watched == {MANIFESTS[package], VERSION_FILE, BUILD_HOOK, ROOT / "pyproject.toml"}


@pytest.mark.parametrize("package", PACKAGES)
def test_built_package_version_equals_the_version_file(package: str) -> None:
    assert metadata.version(package) == VERSION


@pytest.mark.parametrize("package", PACKAGES)
def test_built_package_floors_equal_the_version_file(package: str) -> None:
    floors = _repository_floors(package, metadata.requires(package) or [])

    assert set(floors.values()) <= {FLOOR}, floors


def test_optional_catalog_records_a_repository_package_at_the_version() -> None:
    record = ecosystem_package_record("di-effect-stdlib")

    assert record.latest_supported_version == VERSION
    assert optional_dependency_version_spec(record) is None


def test_floors_between_repository_packages_are_found() -> None:
    built = [metadata.requires(package) or [] for package in PACKAGES]

    assert any(map(_repository_floors, PACKAGES, built, strict=True))
