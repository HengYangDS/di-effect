"""Tests for observability integration registry drift boundaries."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_observability.runtime.integrations.dependencies import observability_dependency_probe
from di_effect_observability.runtime.integrations.registry import dependency_descriptor
from di_effect_observability.runtime.integrations.registry import dependency_ids
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_observability_registry_records_latest_supported_versions() -> None:
    for dependency in dependency_ids():
        package = dependency_descriptor(dependency).package
        catalog_package = ecosystem_package_record(package.distribution)

        assert package.latest_supported_version == catalog_package.latest_supported_version


def test_observability_optional_dependencies_are_derived_from_registry() -> None:
    for dependency in dependency_ids():
        descriptor = dependency_descriptor(dependency)
        probe = observability_dependency_probe(dependency)

        assert probe.dependency_id == descriptor.dependency_id
        assert probe.distribution == descriptor.package.distribution
        assert probe.import_path == descriptor.package.import_path


def test_observability_registry_is_pyproject_optional_dependency_authority() -> None:
    pyproject = load_toml_mapping(
        repository_root() / "packages/di-effect-observability/pyproject.toml",
        encoding="utf-8",
    )
    optional_dependencies = pyproject["project"]["optional-dependencies"]

    for dependency in dependency_ids():
        descriptor = dependency_descriptor(dependency)
        assert (
            descriptor.package.requirement
            in optional_dependencies[descriptor.package.optional_extra]
        )


def test_observability_plugins_do_not_redeclare_optional_dependency_facts() -> None:
    root = repository_root()
    paths = (
        root / "packages/di-effect-observability/src/di_effect_observability/plugins/logging.py",
        root / "packages/di-effect-observability/src/di_effect_observability/plugins/metrics.py",
        root
        / "packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py",
        root / "packages/di-effect-observability/src/di_effect_observability/runtime/resources.py",
    )

    for path in paths:
        text = path.read_text(encoding="utf-8")
        assert "optional(" not in text
