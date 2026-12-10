"""Tests that every manifest names the repository's licence by one SPDX expression."""

# ============================================================================
# Imports
# ============================================================================

import email
import subprocess
import tomllib
import zipfile
from pathlib import Path
from typing import Any

import pytest
from packaging.requirements import Requirement
from packaging.version import Version

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

EXPRESSION = "Apache-2.0"
# The first Hatchling release that writes the expression as `License-Expression`; an earlier one
# accepts the string and writes it as free text.
HATCHLING_FLOOR = Version("1.27.0")
MANIFESTS = (
    repository_root() / "pyproject.toml",
    *sorted((repository_root() / "packages").glob("*/pyproject.toml")),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _manifest(path: Path) -> dict[str, Any]:
    """Return one parsed manifest."""
    return tomllib.loads(path.read_text(encoding="utf-8"))


def _name(path: Path) -> str:
    """Return a manifest's path relative to the repository, as a test identifier."""
    return str(path.relative_to(repository_root()))


# ============================================================================
# Tests
# ============================================================================


def test_the_licence_file_is_the_apache_licence_2_0() -> None:
    lines = (repository_root() / "LICENSE").read_text(encoding="utf-8").splitlines()

    assert lines[0].strip() == "Apache License"
    assert lines[1].strip() == "Version 2.0, January 2004"


def test_the_root_and_nine_packages_are_read() -> None:
    assert len(MANIFESTS) == 10


@pytest.mark.parametrize("path", MANIFESTS, ids=_name)
def test_a_manifest_declares_the_licence_as_one_spdx_expression(path: Path) -> None:
    assert _manifest(path)["project"]["license"] == EXPRESSION


@pytest.mark.parametrize("path", MANIFESTS, ids=_name)
def test_a_manifest_admits_no_hatchling_that_writes_free_text(path: Path) -> None:
    requirements = [Requirement(item) for item in _manifest(path)["build-system"]["requires"]]
    hatchling = next(item for item in requirements if item.name == "hatchling")

    assert hatchling.specifier.contains(HATCHLING_FLOOR)
    assert not hatchling.specifier.contains(Version("1.26.3"))


def test_a_built_package_carries_the_licence_expression(tmp_path: Path) -> None:
    directory = tmp_path / "wheels"
    built = {}
    for manifest in MANIFESTS[1:]:
        result = subprocess.run(
            [
                "uv",
                "build",
                "--quiet",
                "--offline",
                "--no-sources",
                "--wheel",
                "--out-dir",
                str(directory),
                str(manifest.parent),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert result.returncode == 0, result.stderr
        stem = manifest.parent.name.removeprefix("di-effect-").replace("-", "_")
        wheel = next(directory.glob(f"di_effect_{stem}-*.whl"))
        with zipfile.ZipFile(wheel) as archive:
            name = next(
                entry for entry in archive.namelist() if entry.endswith(".dist-info/METADATA")
            )
            fields = email.message_from_bytes(archive.read(name))
        built[manifest.parent.name] = (fields.get("License-Expression"), fields.get("License"))

    # The metadata field itself, not the one the build backend also fills from a free-text licence.
    assert built == dict.fromkeys(built, (EXPRESSION, None))
