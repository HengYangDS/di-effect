"""Tests for CLI presentation optional dependency registry drift boundaries."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.presentation.dependencies import presentation_dependency_probe
from di_effect_cli.presentation.registry import dependency_descriptor
from di_effect_cli.presentation.registry import dependency_ids
from di_effect_core.optional.catalog import ecosystem_package_record
from tests._factories import registry_probe_sources
from tests._factories import repository_root
from tests._toml import load_toml_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_presentation_registry_records_latest_supported_versions() -> None:
    for dependency in dependency_ids():
        package = dependency_descriptor(dependency).package
        catalog_package = ecosystem_package_record(package.distribution)

        assert package.latest_supported_version == catalog_package.latest_supported_version


def test_presentation_optional_dependencies_are_derived_from_registry() -> None:
    for dependency in dependency_ids():
        descriptor = dependency_descriptor(dependency)
        probe = presentation_dependency_probe(dependency)

        assert probe.dependency_id == descriptor.dependency_id
        assert probe.distribution == descriptor.package.distribution
        assert probe.import_path == descriptor.package.import_path


def test_presentation_registry_is_pyproject_optional_dependency_authority() -> None:
    pyproject = load_toml_mapping_file(
        repository_root() / "packages/di-effect-cli/pyproject.toml",
        encoding="utf-8",
    )
    optional_dependencies = pyproject["project"]["optional-dependencies"]

    for dependency in dependency_ids():
        descriptor = dependency_descriptor(dependency)
        assert (
            descriptor.package.requirement
            in optional_dependencies[descriptor.package.optional_extra]
        )


def test_console_does_not_redeclare_presentation_optional_dependency_facts() -> None:
    path = repository_root() / "packages/di-effect-cli/src/di_effect_cli/console.py"

    assert registry_probe_sources(path) == {"di_effect_cli.presentation.registry"}
