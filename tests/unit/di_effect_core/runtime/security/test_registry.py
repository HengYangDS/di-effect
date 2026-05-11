"""Tests for security dependency registry drift boundaries."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_core.optional.dependencies import optional_dependency_version_spec
from di_effect_security.dependencies import security_dependency_probe
from di_effect_security.registry import DEPENDENCY_BCRYPT
from di_effect_security.registry import DEPENDENCY_CRYPTOGRAPHY
from di_effect_security.registry import DEPENDENCY_PYJWT
from di_effect_security.registry import dependency_descriptor
from di_effect_security.registry import dependency_ids
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_security_registry_records_catalog_package_facts() -> None:
    for dependency in dependency_ids():
        package = dependency_descriptor(dependency).package
        catalog_package = ecosystem_package_record(package.distribution)

        assert package.latest_supported_version == catalog_package.latest_supported_version
        assert package.import_path == catalog_package.import_path


def test_security_optional_dependencies_are_derived_from_registry() -> None:
    for dependency in dependency_ids():
        descriptor = dependency_descriptor(dependency)
        probe = security_dependency_probe(dependency)

        assert probe.dependency_id == descriptor.dependency_id
        assert probe.distribution == descriptor.package.distribution
        assert probe.import_path == descriptor.package.import_path


def test_security_registry_is_pyproject_optional_dependency_authority() -> None:
    pyproject = load_toml_mapping(
        repository_root() / 'packages/di-effect-security/pyproject.toml',
        encoding='utf-8',
    )
    optional_dependencies = pyproject['project']['optional-dependencies']

    for dependency in dependency_ids():
        descriptor = dependency_descriptor(dependency)
        assert (
            descriptor.package.requirement
            in optional_dependencies[descriptor.package.optional_extra]
        )


def test_security_dependency_runtime_specs_keep_old_python_compatibility_floor() -> None:
    assert optional_dependency_version_spec(dependency_descriptor(DEPENDENCY_BCRYPT).package) == (
        '>=3.2.0'
    )
    assert optional_dependency_version_spec(
        dependency_descriptor(DEPENDENCY_CRYPTOGRAPHY).package
    ) == ('>=3.4.0')
    assert optional_dependency_version_spec(dependency_descriptor(DEPENDENCY_PYJWT).package) == (
        '>=2.3.0'
    )


def test_security_surface_does_not_redeclare_optional_dependency_facts() -> None:
    text = (
        repository_root() / 'packages/di-effect-security/src/di_effect_security/security.py'
    ).read_text(encoding='utf-8')

    assert 'from di_effect_core.optional.core import optional' not in text
    assert "optional('" not in text


def test_security_ids_keep_expected_order() -> None:
    assert dependency_ids() == (
        DEPENDENCY_BCRYPT,
        DEPENDENCY_CRYPTOGRAPHY,
        DEPENDENCY_PYJWT,
    )
