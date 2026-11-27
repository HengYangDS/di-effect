"""Tests for stdlib optional dependency registry drift boundaries."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.dependencies import stdlib_dependency_probe
from di_effect_stdlib.registry import dependency_descriptor
from di_effect_stdlib.registry import dependency_ids
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_stdlib_registry_records_latest_supported_versions() -> None:
    for dependency in dependency_ids():
        package = dependency_descriptor(dependency).package
        catalog_package = ecosystem_package_record(package.distribution)

        assert package.latest_supported_version == catalog_package.latest_supported_version


def test_stdlib_optional_dependencies_are_derived_from_registry() -> None:
    for dependency in dependency_ids():
        descriptor = dependency_descriptor(dependency)
        probe = stdlib_dependency_probe(dependency)

        assert probe.dependency_id == descriptor.dependency_id
        assert probe.distribution == descriptor.package.distribution
        assert probe.import_path == descriptor.package.import_path


def test_stdlib_registry_is_pyproject_optional_dependency_authority() -> None:
    pyproject = load_toml_mapping(
        repository_root() / "packages/di-effect-stdlib/pyproject.toml",
        encoding="utf-8",
    )
    optional_dependencies = pyproject["project"]["optional-dependencies"]

    for dependency in dependency_ids():
        descriptor = dependency_descriptor(dependency)
        optional_extra = descriptor.package.optional_extra
        if optional_extra is None:
            continue
        assert descriptor.package.requirement in optional_dependencies[optional_extra]


def test_stdlib_modules_do_not_redeclare_external_optional_dependency_facts() -> None:
    root = repository_root()
    paths = (
        root / "packages/di-effect-stdlib/src/di_effect_stdlib/casting/converters.py",
        root / "packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/core.py",
        root / "packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/formats/dotenv.py",
        root / "packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/formats/toml.py",
        root / "packages/di-effect-stdlib/src/di_effect_stdlib/interop/collections.py",
        root / "packages/di-effect-stdlib/src/di_effect_stdlib/interop/serialization.py",
        root / "packages/di-effect-stdlib/src/di_effect_stdlib/interop/validation.py",
        root / "packages/di-effect-stdlib/src/di_effect_stdlib/runtime/parallel.py",
        root / "packages/di-effect-stdlib/src/di_effect_stdlib/runtime/system.py",
        root / "packages/di-effect-stdlib/src/di_effect_stdlib/text.py",
    )

    for path in paths:
        text = path.read_text(encoding="utf-8")
        assert "optional('" not in text
