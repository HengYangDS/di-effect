"""Tests for AI provider registry drift boundaries."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_ai.providers.dependencies import ai_provider_dependency_probe
from di_effect_ai.providers.registry import provider_descriptor
from di_effect_ai.providers.registry import provider_ids
from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_ai_provider_registry_records_latest_supported_versions() -> None:
    for provider in provider_ids():
        package = provider_descriptor(provider).package
        catalog_package = ecosystem_package_record(package.distribution)

        assert package.latest_supported_version == catalog_package.latest_supported_version


def test_ai_optional_dependencies_are_derived_from_registry() -> None:
    for provider in provider_ids():
        descriptor = provider_descriptor(provider)
        probe = ai_provider_dependency_probe(provider)

        assert probe.dependency_id == descriptor.provider_id
        assert probe.distribution == descriptor.package.distribution
        assert probe.import_path == descriptor.package.import_path


def test_ai_registry_is_pyproject_optional_dependency_authority() -> None:
    pyproject = load_toml_mapping(
        repository_root() / 'packages/di-effect-ai/pyproject.toml',
        encoding='utf-8',
    )
    optional_dependencies = pyproject['project']['optional-dependencies']

    for provider in provider_ids():
        descriptor = provider_descriptor(provider)
        assert optional_dependencies[descriptor.package.optional_extra] == [
            descriptor.package.requirement
        ]


def test_generated_ai_requirements_follow_registry() -> None:
    text = (
        repository_root() / '.config/requirements/requirements-optional-pydantic2.txt'
    ).read_text(encoding='utf-8')

    for provider in provider_ids():
        assert provider_descriptor(provider).package.requirement in text
