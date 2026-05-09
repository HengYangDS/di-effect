"""Tests for governance integration registry drift boundaries."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_governance.runtime.integrations.dependencies import governance_dependency_probe
from di_effect_governance.runtime.integrations.registry import INTEGRATION_MARQUEZ
from di_effect_governance.runtime.integrations.registry import INTEGRATION_OPENLINEAGE
from di_effect_governance.runtime.integrations.registry import integration_descriptor
from di_effect_governance.runtime.integrations.registry import integration_requirement
from di_effect_governance.runtime.integrations.registry import package_integration_ids
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_governance_registry_records_latest_supported_versions() -> None:
    for integration in package_integration_ids():
        package = integration_descriptor(integration).package
        assert package is not None
        catalog_package = ecosystem_package_record(package.distribution)

        assert package.latest_supported_version == catalog_package.latest_supported_version
    assert integration_descriptor(INTEGRATION_MARQUEZ).package is None


def test_openlineage_distribution_is_current_python_client() -> None:
    descriptor = integration_descriptor(INTEGRATION_OPENLINEAGE)

    assert descriptor.package.distribution == 'openlineage-python'
    assert 'openlineage-client' not in descriptor.package.requirement


def test_governance_optional_dependencies_are_derived_from_registry() -> None:
    for integration in package_integration_ids():
        descriptor = integration_descriptor(integration)
        probe = governance_dependency_probe(integration)

        assert descriptor.package is not None
        assert probe.dependency_id == descriptor.integration_id
        assert probe.distribution == descriptor.package.distribution
        assert probe.import_path == descriptor.package.import_path


def test_service_only_integration_has_no_python_requirement() -> None:
    with pytest.raises(ValueError, match='not backed by a Python optional dependency'):
        integration_requirement(INTEGRATION_MARQUEZ)


def test_governance_registry_is_pyproject_optional_dependency_authority() -> None:
    pyproject = load_toml_mapping(
        repository_root() / 'packages/di-effect-governance/pyproject.toml',
        encoding='utf-8',
    )
    optional_dependencies = pyproject['project']['optional-dependencies']

    for integration in package_integration_ids():
        descriptor = integration_descriptor(integration)
        assert descriptor.package is not None
        assert optional_dependencies[descriptor.package.optional_extra] == [
            descriptor.package.requirement
        ]


def test_generated_governance_requirements_follow_registry() -> None:
    text = (
        repository_root() / '.config/requirements/requirements-optional-pydantic2-governance.txt'
    ).read_text(encoding='utf-8')

    for integration in package_integration_ids():
        descriptor = integration_descriptor(integration)
        assert descriptor.package is not None
        assert descriptor.package.requirement in text
