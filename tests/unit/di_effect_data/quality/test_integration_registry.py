"""Tests for data-quality integration registry drift boundaries."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_data.quality.integrations.dependencies import quality_dependency_probe
from di_effect_data.quality.integrations.registry import integration_descriptor
from di_effect_data.quality.integrations.registry import integration_ids
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_quality_registry_records_latest_supported_versions() -> None:
    for integration in integration_ids():
        package = integration_descriptor(integration).package
        catalog_package = ecosystem_package_record(package.distribution)

        assert package.latest_supported_version == catalog_package.latest_supported_version


def test_quality_optional_dependencies_are_derived_from_registry() -> None:
    for integration in integration_ids():
        descriptor = integration_descriptor(integration)
        probe = quality_dependency_probe(integration)

        assert probe.dependency_id == descriptor.integration_id
        assert probe.distribution == descriptor.package.distribution
        assert probe.import_path == descriptor.package.import_path


def test_quality_registry_is_pyproject_optional_dependency_authority() -> None:
    pyproject = load_toml_mapping(
        repository_root() / 'packages/di-effect-data/pyproject.toml',
        encoding='utf-8',
    )
    optional_dependencies = pyproject['project']['optional-dependencies']

    for integration in integration_ids():
        descriptor = integration_descriptor(integration)
        assert optional_dependencies[descriptor.package.optional_extra] == [
            descriptor.package.requirement
        ]


def test_generated_dataeng_requirements_follow_quality_registry() -> None:
    text = (
        repository_root() / '.config/requirements/requirements-optional-pydantic2-dataeng.txt'
    ).read_text(encoding='utf-8')

    for integration in integration_ids():
        assert integration_descriptor(integration).package.requirement in text


def test_py312_dataeng_lock_excludes_soda_dask_sql_source_build_path() -> None:
    root = repository_root()
    manifest_text = (
        root / '.config/requirements/requirements-optional-pydantic2-dataeng.txt'
    ).read_text(encoding='utf-8')
    lock_text = (
        root / '.config/requirements/requirements-optional-pydantic2-dataeng.lock'
    ).read_text(encoding='utf-8')
    expected_requirement = (
        "soda-core-pandas-dask>=3.5.6; python_version >= '3.9' and python_version < '3.12'"
    )

    assert expected_requirement in manifest_text
    assert 'soda-core-pandas-dask' not in lock_text
    assert 'dask-sql' not in lock_text


def test_quality_engine_surface_does_not_redeclare_engine_optional_facts() -> None:
    text = (
        repository_root() / 'packages/di-effect-data/src/di_effect_data/quality/engines.py'
    ).read_text(encoding='utf-8')

    assert "optional('great-expectations'" not in text
    assert "optional('soda-core-pandas-dask'" not in text
