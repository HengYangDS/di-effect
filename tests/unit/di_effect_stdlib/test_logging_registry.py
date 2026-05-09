"""Tests for stdlib logging optional dependency registry drift boundaries."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.logging.backends.dependencies import logging_dependency_probe
from di_effect_stdlib.logging.backends.registry import dependency_descriptor
from di_effect_stdlib.logging.backends.registry import dependency_ids
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_logging_registry_records_latest_supported_versions() -> None:
    for dependency in dependency_ids():
        package = dependency_descriptor(dependency).package
        catalog_package = ecosystem_package_record(package.distribution)

        assert package.latest_supported_version == catalog_package.latest_supported_version


def test_logging_optional_dependencies_are_derived_from_registry() -> None:
    for dependency in dependency_ids():
        descriptor = dependency_descriptor(dependency)
        probe = logging_dependency_probe(dependency)

        assert probe.dependency_id == descriptor.dependency_id
        assert probe.distribution == descriptor.package.distribution
        assert probe.import_path == descriptor.package.import_path


def test_logging_registry_is_pyproject_optional_dependency_authority() -> None:
    pyproject = load_toml_mapping(
        repository_root() / 'packages/di-effect-stdlib/pyproject.toml',
        encoding='utf-8',
    )
    optional_dependencies = pyproject['project']['optional-dependencies']

    for dependency in dependency_ids():
        descriptor = dependency_descriptor(dependency)
        assert (
            descriptor.package.requirement
            in optional_dependencies[descriptor.package.optional_extra]
        )


def test_logging_modules_do_not_redeclare_external_optional_dependency_facts() -> None:
    root = repository_root()
    paths = (
        root / 'packages/di-effect-stdlib/src/di_effect_stdlib/logging/core.py',
        root / 'packages/di-effect-stdlib/src/di_effect_stdlib/logging/output.py',
    )

    for path in paths:
        text = path.read_text(encoding='utf-8')
        assert "optional('structlog'" not in text
        assert "optional('rich'" not in text
