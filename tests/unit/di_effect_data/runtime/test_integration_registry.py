"""Tests for data-runtime integration registry drift boundaries."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_data.runtime.integrations.dependencies import data_runtime_dependency_probe
from di_effect_data.runtime.integrations.registry import dependency_descriptor
from di_effect_data.runtime.integrations.registry import dependency_ids
from tests._factories import repository_root
from tests._toml import load_toml_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_data_runtime_registry_records_latest_supported_versions() -> None:
    for dependency in dependency_ids():
        package = dependency_descriptor(dependency).package
        catalog_package = ecosystem_package_record(package.distribution)

        assert package.latest_supported_version == catalog_package.latest_supported_version


def test_data_runtime_optional_dependencies_are_derived_from_registry() -> None:
    for dependency in dependency_ids():
        descriptor = dependency_descriptor(dependency)
        probe = data_runtime_dependency_probe(dependency)

        assert probe.dependency_id == descriptor.dependency_id
        assert probe.distribution == descriptor.package.distribution
        assert probe.import_path == descriptor.package.import_path


def test_data_runtime_registry_is_pyproject_optional_dependency_authority() -> None:
    pyproject = load_toml_mapping_file(
        repository_root() / "packages/di-effect-data/pyproject.toml",
        encoding="utf-8",
    )
    optional_dependencies = pyproject["project"]["optional-dependencies"]

    for dependency in dependency_ids():
        descriptor = dependency_descriptor(dependency)
        extra = descriptor.package.optional_extra
        assert extra is not None
        assert descriptor.package.requirement in optional_dependencies[extra]


def test_data_runtime_surfaces_do_not_redeclare_optional_dependency_facts() -> None:
    root = repository_root()
    paths = (
        root / "packages/di-effect-data/src/di_effect_data/io/storage/delta.py",
        root / "packages/di-effect-data/src/di_effect_data/io/tabular/dependencies.py",
        root / "packages/di-effect-data/src/di_effect_data/memmap/runtime/dependencies.py",
        root / "packages/di-effect-data/src/di_effect_data/pipeline/spec/schedule.py",
        root / "packages/di-effect-data/src/di_effect_data/quality/engines.py",
        root / "packages/di-effect-data/src/di_effect_data/runtime/clients.py",
    )

    for path in paths:
        text = path.read_text(encoding="utf-8")
        assert "optional(" not in text
