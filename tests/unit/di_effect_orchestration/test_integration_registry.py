"""Tests for orchestration integration registry drift boundaries."""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import cast

from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_orchestration.runtime.integrations.dependencies import integration_dependency_probe
from di_effect_orchestration.runtime.integrations.registry import integration_descriptor
from di_effect_orchestration.runtime.integrations.registry import integration_ids
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from tests._factories import repository_root

if TYPE_CHECKING:
    from collections.abc import Mapping

# ============================================================================
# Tests
# ============================================================================


def test_integration_registry_records_latest_supported_versions() -> None:
    for integration in integration_ids():
        package = integration_descriptor(integration).package
        catalog_package = ecosystem_package_record(package.distribution)

        assert package.latest_supported_version == catalog_package.latest_supported_version


def test_integration_optional_dependencies_are_derived_from_registry() -> None:
    for integration in integration_ids():
        descriptor = integration_descriptor(integration)
        probe = integration_dependency_probe(integration)

        assert probe.dependency_id == descriptor.integration_id
        assert probe.distribution == descriptor.package.distribution
        assert probe.import_path == descriptor.package.import_path


def test_integration_registry_is_pyproject_optional_dependency_authority() -> None:
    pyproject = load_toml_mapping(
        repository_root() / 'packages/di-effect-orchestration/pyproject.toml',
        encoding='utf-8',
    )
    project = cast('Mapping[str, object]', pyproject['project'])
    optional_dependencies = cast('Mapping[str, object]', project['optional-dependencies'])

    for integration in integration_ids():
        descriptor = integration_descriptor(integration)
        optional_extra = descriptor.package.optional_extra
        assert optional_extra is not None
        assert optional_dependencies[optional_extra] == [descriptor.package.requirement]


def test_generated_orchestration_requirements_follow_integration_registry() -> None:
    text = (
        repository_root() / '.config/requirements/requirements-optional-pydantic-orchestration.txt'
    ).read_text(encoding='utf-8')

    for integration in integration_ids():
        assert integration_descriptor(integration).package.requirement in text


def test_stream_surfaces_do_not_redeclare_optional_dependency_facts() -> None:
    root = repository_root()
    paths = (
        root / 'packages/di-effect-orchestration/src/di_effect_orchestration/stream/kafka.py',
        root / 'packages/di-effect-orchestration/src/di_effect_orchestration/stream/rabbitmq.py',
        root / 'packages/di-effect-orchestration/src/di_effect_orchestration/patterns/reactive.py',
    )

    for path in paths:
        text = path.read_text(encoding='utf-8')
        assert 'optional(' not in text
