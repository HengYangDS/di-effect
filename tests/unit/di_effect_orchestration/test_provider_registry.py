"""Tests for orchestration provider registry drift boundaries."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_orchestration.runtime.providers.projection.formats import (
    provider_default_export_format,
)
from di_effect_orchestration.runtime.providers.projection.formats import (
    resolve_provider_export_format,
)
from di_effect_orchestration.runtime.providers.projection.manifests import provider_manifest
from di_effect_orchestration.runtime.providers.registry import PROVIDER_AIRFLOW
from di_effect_orchestration.runtime.providers.registry import PROVIDER_DAGSTER
from di_effect_orchestration.runtime.providers.registry import PROVIDER_DOLPHINSCHEDULER
from di_effect_orchestration.runtime.providers.registry import PROVIDER_PREFECT
from di_effect_orchestration.runtime.providers.registry import provider_descriptor
from di_effect_orchestration.runtime.providers.registry import provider_ids
from di_effect_orchestration.runtime.providers.registry import provider_image_reference
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_provider_registry_records_latest_supported_provider_versions() -> None:
    descriptors = {provider: provider_descriptor(provider) for provider in provider_ids()}

    for descriptor in descriptors.values():
        catalog_package = ecosystem_package_record(descriptor.package.distribution)
        assert descriptor.package.dependency == catalog_package
        assert (
            descriptor.package.latest_supported_version == catalog_package.latest_supported_version
        )
    airflow_version = descriptors[PROVIDER_AIRFLOW].package.latest_supported_version
    prefect_version = descriptors[PROVIDER_PREFECT].package.latest_supported_version

    assert provider_image_reference(PROVIDER_AIRFLOW) == (
        f'mirror.gcr.io/apache/airflow:{airflow_version}-python3.12'
    )
    assert provider_image_reference(PROVIDER_PREFECT) == (
        f'prefecthq/prefect:{prefect_version}-python3.12'
    )
    assert provider_image_reference(PROVIDER_DOLPHINSCHEDULER) == (
        'apache/dolphinscheduler-standalone-server:3.4.1'
    )


def test_provider_manifest_is_assembled_from_registry_descriptor() -> None:
    for provider in provider_ids():
        descriptor = provider_descriptor(provider)
        manifest = provider_manifest(provider)

        assert manifest.name == descriptor.provider_id
        assert manifest.export_formats == descriptor.export_formats
        assert manifest.capabilities == descriptor.capabilities
        assert manifest.version == descriptor.package.latest_supported_version


def test_provider_export_format_resolution_is_registry_backed() -> None:
    for provider in provider_ids():
        descriptor = provider_descriptor(provider)

        assert provider_default_export_format(provider) == descriptor.default_export_format
        assert resolve_provider_export_format(provider) == descriptor.default_export_format
        assert (
            resolve_provider_export_format(provider, descriptor.export_formats[-1])
            == descriptor.export_formats[-1]
        )
        assert (
            resolve_provider_export_format(
                provider,
                configured=descriptor.export_formats[-1],
            )
            == descriptor.export_formats[-1]
        )
        with pytest.raises(ValueError, match='export_format must be one of'):
            resolve_provider_export_format(provider, 'not-supported')


def test_platform_adapters_do_not_redeclare_provider_manifest_facts() -> None:
    root = repository_root()
    adapter_paths = (
        root / 'packages/di-effect-orchestration/src/di_effect_orchestration/platforms/airflow.py',
        root / 'packages/di-effect-orchestration/src/di_effect_orchestration/platforms/dagster.py',
        root / 'packages/di-effect-orchestration/src/di_effect_orchestration/platforms/prefect.py',
        root
        / 'packages/di-effect-orchestration/src/di_effect_orchestration/platforms/dolphinscheduler.py',
    )
    forbidden_fragments = (
        'export_formats=',
        'capabilities=',
        'latest_supported_version',
        'ProviderPackage',
        'ProviderImage',
        'runtime.providers.model',
        'require_optional(',
        'optional(',
    )

    for path in adapter_paths:
        text = path.read_text(encoding='utf-8')
        for fragment in forbidden_fragments:
            assert fragment not in text


def test_provider_registry_is_pyproject_optional_dependency_authority() -> None:
    root = repository_root()
    pyproject = load_toml_mapping(
        root / 'packages/di-effect-orchestration/pyproject.toml',
        encoding='utf-8',
    )
    optional_dependencies = pyproject['project']['optional-dependencies']

    for provider in provider_ids():
        descriptor = provider_descriptor(provider)
        assert optional_dependencies[descriptor.optional_extra] == [descriptor.package.requirement]


def test_generated_orchestration_requirements_follow_provider_registry() -> None:
    text = (
        repository_root() / '.config/requirements/requirements-optional-pydantic2-orchestration.txt'
    ).read_text(encoding='utf-8')

    for provider in provider_ids():
        assert provider_descriptor(provider).package.requirement in text


def test_tool_stack_runtime_versions_follow_provider_registry() -> None:
    root = repository_root()

    assert provider_image_reference(PROVIDER_AIRFLOW) in (
        root / 'tools/airflow/docker-compose.airflow.yml'
    ).read_text(encoding='utf-8')
    assert provider_image_reference(PROVIDER_PREFECT) in (
        root / 'tools/prefect/docker-compose.prefect.yml'
    ).read_text(encoding='utf-8')
    assert provider_image_reference(PROVIDER_DOLPHINSCHEDULER) in (
        root / 'tools/dolphinscheduler/docker-compose.dolphinscheduler.yml'
    ).read_text(encoding='utf-8')

    dagster_dockerfile = (root / 'tools/dagster/Dockerfile').read_text(encoding='utf-8')
    for requirement in provider_descriptor(PROVIDER_DAGSTER).package.runtime_packages:
        assert requirement in dagster_dockerfile


def test_pydantic2_requirements_exclude_yanked_grpc_resolution() -> None:
    root = repository_root()
    pyproject = load_toml_mapping(root / 'pyproject.toml', encoding='utf-8')
    constraints = pyproject['tool']['di_effect']['optional_requirements_constraints']['pydantic2']

    assert 'grpcio!=1.78.1' in constraints
    assert 'grpcio-health-checking!=1.78.1' in constraints
    for path in sorted(
        (root / '.config/requirements').glob('requirements-optional-pydantic2*.lock')
    ):
        text = path.read_text(encoding='utf-8')
        assert 'grpcio==1.78.1' not in text
        assert 'grpcio-health-checking==1.78.1' not in text
