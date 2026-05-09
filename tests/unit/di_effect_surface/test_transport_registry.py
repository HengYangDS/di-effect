"""Tests for surface transport registry drift boundaries."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_core.optional.dependencies import optional_dependency_version_spec
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_surface.transport.dependencies import transport_dependency_probe
from di_effect_surface.transport.registry import TRANSPORT_GRPC
from di_effect_surface.transport.registry import TRANSPORT_MCP
from di_effect_surface.transport.registry import transport_descriptor
from di_effect_surface.transport.registry import transport_ids
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_transport_registry_records_catalog_package_facts() -> None:
    for transport in transport_ids():
        package = transport_descriptor(transport).package
        catalog_package = ecosystem_package_record(package.distribution)

        assert package.latest_supported_version == catalog_package.latest_supported_version
        assert package.import_path == catalog_package.import_path


def test_transport_optional_dependencies_are_derived_from_registry() -> None:
    for transport in transport_ids():
        descriptor = transport_descriptor(transport)
        probe = transport_dependency_probe(transport)

        assert probe.dependency_id == descriptor.transport_id
        assert probe.distribution == descriptor.package.distribution
        assert probe.import_path == descriptor.package.import_path


def test_transport_registry_is_pyproject_optional_dependency_authority() -> None:
    pyproject = load_toml_mapping(
        repository_root() / 'packages/di-effect-surface/pyproject.toml',
        encoding='utf-8',
    )
    optional_dependencies = pyproject['project']['optional-dependencies']

    for transport in transport_ids():
        descriptor = transport_descriptor(transport)
        assert (
            descriptor.package.requirement
            in optional_dependencies[descriptor.package.optional_extra]
        )


def test_grpc_transport_keeps_runtime_compatibility_floor() -> None:
    descriptor = transport_descriptor(TRANSPORT_GRPC)
    pyproject = load_toml_mapping(
        repository_root() / 'packages/di-effect-surface/pyproject.toml',
        encoding='utf-8',
    )
    optional_dependencies = pyproject['project']['optional-dependencies']

    assert descriptor.package.latest_supported_version == '1.80.0'
    assert optional_dependency_version_spec(descriptor.package) == '>=1.48.0'
    assert (
        "grpcio>=1.48.0; python_version >= '3.7' and python_version < '3.9'"
        in optional_dependencies[TRANSPORT_GRPC]
    )


def test_transport_surfaces_do_not_redeclare_optional_dependency_facts() -> None:
    root = repository_root()
    paths = (
        root / 'packages/di-effect-surface/src/di_effect_surface/transport/grpc.py',
        root / 'packages/di-effect-surface/src/di_effect_surface/transport/mcp.py',
    )

    for path in paths:
        text = path.read_text(encoding='utf-8')
        assert 'from di_effect_core.optional.core import optional' not in text
        assert "optional('" not in text


def test_transport_ids_keep_expected_order() -> None:
    assert transport_ids() == (TRANSPORT_GRPC, TRANSPORT_MCP)
