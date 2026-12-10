"""Tests for the optional-dependency aggregate of di-effect-governance."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
import tomllib
from pathlib import Path

# ============================================================================
# Test Data
# ============================================================================

MANIFEST = (
    Path(__file__).resolve().parents[3] / "packages" / "di-effect-governance" / "pyproject.toml"
)
SOURCE = MANIFEST.parent / "src"
# ============================================================================
# Tests
# ============================================================================


def test_all_aggregate_lists_every_extra() -> None:
    extras = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))["project"]["optional-dependencies"]
    aggregated = {entry.split("[", 1)[1].rstrip("]") for entry in extras["all"]}

    assert aggregated == set(extras) - {"all"}


def _distribution(entry: str) -> str:
    """Return a requirement's distribution name, normalized as PEP 503 normalizes it."""
    name = re.split(r"[<>=!~;\s\[]", entry.strip(), maxsplit=1)[0]
    return re.sub(r"[-_.]+", "-", name).lower()


def _imported_modules() -> set[str]:
    """Return the top-level modules that every module of the package imports."""
    modules: set[str] = set()
    for path in SOURCE.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.add(node.module)
    return modules


def test_the_package_declares_no_openmetadata_ingestion() -> None:
    project = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))["project"]
    declared = list(project.get("dependencies", []))
    for entries in project.get("optional-dependencies", {}).values():
        declared.extend(entries)

    imported = _imported_modules()

    assert "openmetadata-ingestion" not in {_distribution(entry) for entry in declared}
    # The scan read the package: an empty set would pass the check below without reading anything.
    assert any(module.startswith("di_effect_") for module in imported)
    assert "openmetadata_ingestion" not in {module.split(".", 1)[0] for module in imported}
