"""Tests for data-quality integration registry drift boundaries."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_data.quality.integrations.dependencies import quality_dependency_probe
from di_effect_data.quality.integrations.dependencies import require_quality_dependency
from di_effect_data.quality.integrations.registry import integration_descriptor
from di_effect_data.quality.integrations.registry import integration_ids
from tests._factories import registry_probe_sources
from tests._factories import repository_root
from tests._toml import load_toml_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_quality_registry_records_latest_supported_versions() -> None:
    for integration in integration_ids():
        package = integration_descriptor(integration).package
        catalog_package = ecosystem_package_record(package.distribution)

        assert package.latest_supported_version == catalog_package.latest_supported_version


def test_quality_optional_dependencies_are_derived_from_registry() -> None:
    for integration in integration_ids():
        descriptor = integration_descriptor(integration)
        probe = quality_dependency_probe(integration)

        assert probe.dependency_id == descriptor.integration_id
        assert probe.distribution == descriptor.package.distribution
        assert probe.import_path == descriptor.package.import_path


def test_quality_registry_is_pyproject_optional_dependency_authority() -> None:
    pyproject = load_toml_mapping_file(
        repository_root() / "packages/di-effect-data/pyproject.toml",
        encoding="utf-8",
    )
    optional_dependencies = pyproject["project"]["optional-dependencies"]

    for integration in integration_ids():
        descriptor = integration_descriptor(integration)
        assert optional_dependencies[descriptor.package.optional_extra] == [
            descriptor.package.requirement
        ]


def test_removed_soda_integration_is_refused_with_its_reason() -> None:
    assert integration_ids() == ("dbt", "great_expectations")

    for refuse in (integration_descriptor, require_quality_dependency):
        with pytest.raises(KeyError) as excinfo:
            refuse("soda")
        (reason,) = excinfo.value.args

        assert "was removed" in reason
        assert "distributed 2023.7.1" in reason
        assert "CVE-2026-23528" in reason
        assert "great_expectations" in reason


def test_unknown_integration_is_refused_by_its_id() -> None:
    with pytest.raises(KeyError) as excinfo:
        integration_descriptor("no-such-engine")

    assert excinfo.value.args == ("no-such-engine",)


def test_quality_engine_surface_does_not_redeclare_engine_optional_facts() -> None:
    path = repository_root() / "packages/di-effect-data/src/di_effect_data/quality/engines.py"

    assert registry_probe_sources(path) == {
        "di_effect_data.runtime.integrations.registry",
        "di_effect_data.quality.integrations.registry",
    }
