"""Tests for shared optional dependency package catalog."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor
from di_effect_core.optional.catalog import ecosystem_package_ids
from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_core.optional.catalog import ecosystem_requirement
from di_effect_core.optional.dependencies import optional_dependency_version_spec
from di_effect_core.optional.registry import package_registry_ids
from di_effect_core.optional.registry import registry_ids
from di_effect_core.optional.registry import registry_record
from di_effect_core.optional.registry import registry_requirement
from tests._factories import repository_root
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_ecosystem_package_catalog_records_shared_package_facts() -> None:
    package = ecosystem_package_record('kafka-python')

    assert package.distribution == 'kafka-python'
    assert package.import_path == 'kafka'
    assert package.latest_supported_version == '2.3.1'
    assert ecosystem_requirement('kafka-python') == 'kafka-python>=2.3.1'


def test_ecosystem_package_catalog_records_compatibility_version_selection() -> None:
    package = ecosystem_package_record('dask')
    descriptor = ecosystem_optional_dependency_descriptor(
        'dask',
        dependency_id='compute-dask',
        optional_extra='dask',
    )

    assert package.latest_supported_version == '2023.7.1'
    assert package.selection_rationale == (
        'aligned with soda-core-pandas-dask dask-sql<2023.10 profile'
    )
    assert descriptor.selection_rationale == package.selection_rationale
    assert optional_dependency_version_spec(package) == '==2023.7.1'


def test_ecosystem_package_catalog_records_soda_python_boundary() -> None:
    package = ecosystem_package_record('soda-core-pandas-dask')

    assert package.requirement == (
        "soda-core-pandas-dask>=3.5.6; python_version >= '3.9' and python_version < '3.12'"
    )
    assert optional_dependency_version_spec(package) == '>=3.5.6'


def test_ecosystem_optional_descriptor_binds_package_local_identity() -> None:
    descriptor = ecosystem_optional_dependency_descriptor(
        'kafka-python',
        dependency_id='stream-kafka',
        optional_extra='kafka',
    )

    assert descriptor.dependency_id == 'stream-kafka'
    assert descriptor.distribution == 'kafka-python'
    assert descriptor.import_path == 'kafka'
    assert descriptor.optional_extra == 'kafka'


def test_ecosystem_optional_descriptor_allows_entrypoint_import_override() -> None:
    descriptor = ecosystem_optional_dependency_descriptor(
        'redis',
        dependency_id='redis-asyncio',
        import_path='redis.asyncio',
        optional_extra='redis',
    )

    assert descriptor.distribution == 'redis'
    assert descriptor.import_path == 'redis.asyncio'


def test_ecosystem_optional_descriptor_allows_version_track_override() -> None:
    descriptor = ecosystem_optional_dependency_descriptor(
        'httpx',
        dependency_id='httpx-legacy',
        optional_extra='api',
        requirement="httpx>=0.27,<0.28; python_version < '3.8'",
        runtime_version_spec='>=0.27,<0.28',
        selection_rationale='legacy httpx track',
    )

    assert (
        descriptor.latest_supported_version
        == ecosystem_package_record('httpx').latest_supported_version
    )
    assert descriptor.requirement == "httpx>=0.27,<0.28; python_version < '3.8'"
    assert descriptor.runtime_version_spec == '>=0.27,<0.28'
    assert descriptor.selection_rationale == 'legacy httpx track'


def test_ecosystem_package_catalog_ids_are_unique() -> None:
    package_ids = ecosystem_package_ids()

    assert len(package_ids) == len(set(package_ids))


def test_ecosystem_package_catalog_has_no_parallel_export_surface() -> None:
    root = repository_root()
    catalog_path = root / 'packages/di-effect-core/src/di_effect_core/optional/catalog.py'
    ids_path = root / 'packages/di-effect-core/src/di_effect_core/optional/ids.py'
    private_ids_path = root / 'packages/di-effect-core/src/di_effect_core/optional/_catalog/ids.py'
    text = catalog_path.read_text(encoding='utf-8')

    assert not ids_path.exists()
    assert private_ids_path.exists()
    assert 'Public Exports' not in text
    assert '_PACKAGE_ID_EXPORTS' not in text
    assert '__all__' not in text
    assert ' = _ids.' not in text


def test_optional_registry_helpers_normalize_domain_local_records() -> None:
    package = ecosystem_optional_dependency_descriptor(
        'httpx',
        dependency_id='api',
        optional_extra='api',
    )
    api_record = TestNamespace(package=package)
    service_record = TestNamespace(package=None)
    registry = {
        'api': api_record,
        'service': service_record,
    }

    assert registry_ids(registry) == ('api', 'service')
    assert package_registry_ids(registry) == ('api',)
    assert registry_record(registry, 'api', field='dependency') is api_record
    assert registry_requirement(registry, 'api', field='dependency') == package.requirement
    with pytest.raises(ValueError, match='not backed by a Python optional dependency'):
        registry_requirement(registry, 'service', field='dependency')
    with pytest.raises(KeyError):
        registry_record(registry, 'missing', field='dependency')


def test_package_registries_bind_external_package_facts_through_catalog() -> None:
    root = repository_root()
    registry_paths = (
        root / 'packages/di-effect-core/src/di_effect_core/optional/registry.py',
        root / 'packages/di-effect-cli/src/di_effect_cli/presentation/registry.py',
        root / 'packages/di-effect-ai/src/di_effect_ai/providers/registry.py',
        root / 'packages/di-effect-adapters/src/di_effect_adapters/integrations/registry.py',
        root / 'packages/di-effect-data/src/di_effect_data/runtime/integrations/registry.py',
        root / 'packages/di-effect-data/src/di_effect_data/quality/integrations/registry.py',
        root
        / 'packages/di-effect-governance/src/di_effect_governance/runtime/integrations/registry.py',
        root
        / 'packages/di-effect-observability/src/di_effect_observability/runtime/integrations/registry.py',
        root
        / 'packages/di-effect-orchestration/src/di_effect_orchestration/runtime/integrations/registry.py',
        root / 'packages/di-effect-security/src/di_effect_security/registry.py',
        root / 'packages/di-effect-stdlib/src/di_effect_stdlib/registry.py',
        root / 'packages/di-effect-stdlib/src/di_effect_stdlib/logging/backends/registry.py',
        root / 'packages/di-effect-surface/src/di_effect_surface/transport/registry.py',
    )

    for path in registry_paths:
        text = path.read_text(encoding='utf-8')
        assert 'OptionalDependencyDescriptor(' not in text


def test_package_dependency_modules_reuse_shared_probe_record_model() -> None:
    root = repository_root()
    dependency_paths = (
        root / 'packages/di-effect-core/src/di_effect_core/optional/probes.py',
        root / 'packages/di-effect-cli/src/di_effect_cli/presentation/dependencies.py',
        root / 'packages/di-effect-ai/src/di_effect_ai/providers/dependencies.py',
        root / 'packages/di-effect-adapters/src/di_effect_adapters/integrations/dependencies.py',
        root / 'packages/di-effect-data/src/di_effect_data/runtime/integrations/dependencies.py',
        root / 'packages/di-effect-data/src/di_effect_data/quality/integrations/dependencies.py',
        root
        / 'packages/di-effect-governance/src/di_effect_governance/runtime/integrations/dependencies.py',
        root
        / 'packages/di-effect-observability/src/di_effect_observability/runtime/integrations/dependencies.py',
        root
        / 'packages/di-effect-orchestration/src/di_effect_orchestration/runtime/integrations/dependencies.py',
        root
        / 'packages/di-effect-orchestration/src/di_effect_orchestration/runtime/providers/dependencies.py',
        root / 'packages/di-effect-security/src/di_effect_security/dependencies.py',
        root / 'packages/di-effect-stdlib/src/di_effect_stdlib/dependencies.py',
        root / 'packages/di-effect-stdlib/src/di_effect_stdlib/logging/backends/dependencies.py',
        root / 'packages/di-effect-surface/src/di_effect_surface/transport/dependencies.py',
    )
    forbidden_fragments = (
        'class AiProviderDependencyProbe',
        'class AdapterDependencyProbe',
        'class DataRuntimeDependencyProbe',
        'class GovernanceDependencyProbe',
        'class IntegrationDependencyProbe',
        'class LoggingDependencyProbe',
        'class ObservabilityDependencyProbe',
        'class PresentationDependencyProbe',
        'class ProviderDependencyProbe',
        'class QualityDependencyProbe',
        'distribution=descriptor.package.distribution',
        'import_path=descriptor.package.import_path',
    )

    for path in dependency_paths:
        text = path.read_text(encoding='utf-8')
        assert 'OptionalDependencyProbe' in text
        for fragment in forbidden_fragments:
            assert fragment not in text
