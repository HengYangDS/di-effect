"""Tests binding the optional extras of di-effect-core to its optional-dependency registry."""

# ============================================================================
# Imports
# ============================================================================

import tomllib

from di_effect_core.optional.registry import dependency_descriptor
from di_effect_core.optional.registry import dependency_ids
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

# The map backend loads `immutables` by name and has no registry record.
UNREGISTERED_EXTRAS = frozenset({"immutables"})

# ============================================================================
# Private Helpers
# ============================================================================


def _extras() -> dict[str, list[str]]:
    manifest = repository_root() / "packages" / "di-effect-core" / "pyproject.toml"
    return tomllib.loads(manifest.read_text(encoding="utf-8"))["project"]["optional-dependencies"]


# ============================================================================
# Tests
# ============================================================================


def test_every_runtime_extra_serves_a_registered_optional_dependency() -> None:
    extras = _extras()
    registered = {dependency_descriptor(name).package.optional_extra for name in dependency_ids()}

    assert set(extras) - {"all"} == registered | UNREGISTERED_EXTRAS


def test_registered_requirements_are_declared_in_their_extra() -> None:
    extras = _extras()

    for name in dependency_ids():
        package = dependency_descriptor(name).package
        assert package.optional_extra is not None
        assert package.requirement in extras[package.optional_extra]


def test_all_aggregate_lists_every_extra() -> None:
    extras = _extras()
    aggregated = {entry.split("[", 1)[1].rstrip("]") for entry in extras["all"]}

    assert aggregated == set(extras) - {"all"}
