"""Tests for the optional-dependency extras of di-effect-data."""

# ============================================================================
# Imports
# ============================================================================

import tomllib
from pathlib import Path

from packaging.requirements import Requirement

from di_effect_adapters.integrations.registry import dependency_descriptor
from di_effect_adapters.integrations.registry import dependency_ids

# ============================================================================
# Test Data
# ============================================================================

MANIFEST = Path(__file__).resolve().parents[3] / "packages" / "di-effect-data" / "pyproject.toml"
# Extras that install an extra of di-effect-adapters, which owns the requirement, the record and the
# probe of the client library: the data extra, then the adapters extra that it installs.
ADAPTER_EXTRA_ALIASES = {"api": "httpx", "kafka": "kafka", "sftp": "sftp"}

# ============================================================================
# Private Helpers
# ============================================================================


def _extras() -> dict[str, list[str]]:
    return tomllib.loads(MANIFEST.read_text(encoding="utf-8"))["project"]["optional-dependencies"]


# ============================================================================
# Tests
# ============================================================================


def test_all_aggregate_lists_every_extra() -> None:
    extras = _extras()
    aggregated = {entry.split("[", 1)[1].rstrip("]") for entry in extras["all"]}

    assert aggregated == set(extras) - {"all"}


def test_adapter_extra_aliases_install_a_registered_adapters_extra() -> None:
    extras = _extras()
    registered = {dependency_descriptor(item).package.optional_extra for item in dependency_ids()}

    for alias, target in ADAPTER_EXTRA_ALIASES.items():
        (requirement,) = (Requirement(entry) for entry in extras[alias])
        assert requirement.name == "di-effect-adapters"
        assert requirement.extras == {target}
        assert target in registered
