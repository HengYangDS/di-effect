"""Tests for connector metadata semantics."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.io.connectors.semantics import CONNECTOR_FTP
from di_effect_data.io.connectors.semantics import CONNECTOR_KAFKA
from di_effect_data.io.connectors.semantics import CONNECTOR_OSS
from di_effect_data.io.connectors.semantics import CONNECTOR_S3
from di_effect_data.io.connectors.semantics import CONNECTOR_SFTP
from di_effect_data.io.connectors.semantics import DIRECTION_SINK
from di_effect_data.io.connectors.semantics import DIRECTION_SOURCE
from di_effect_data.io.connectors.semantics import SINK_TYPE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TYPE_KEY
from di_effect_data.io.connectors.semantics import connector_field_key
from di_effect_data.io.connectors.semantics import connector_prefix
from di_effect_data.io.connectors.semantics import connector_type_key
from di_effect_data.io.connectors.semantics import object_store_connector_kinds
from di_effect_data.io.connectors.semantics import sink_connector_types
from di_effect_data.io.connectors.semantics import sink_field_requirements
from di_effect_data.io.connectors.semantics import source_connector_types
from di_effect_data.io.connectors.semantics import source_field_requirements
from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY

# ============================================================================
# Tests
# ============================================================================


def test_object_store_connector_kinds_are_canonical() -> None:
    assert SOURCE_TYPE_KEY == "source.type"
    assert SINK_TYPE_KEY == "sink.type"
    assert object_store_connector_kinds() == (
        CONNECTOR_S3,
        CONNECTOR_OSS,
        CONNECTOR_FTP,
        CONNECTOR_SFTP,
    )


def test_connector_direction_helpers_are_canonical() -> None:
    assert connector_prefix(DIRECTION_SOURCE) == "source."
    assert connector_prefix(DIRECTION_SINK) == "sink."
    assert connector_type_key(DIRECTION_SOURCE) == SOURCE_TYPE_KEY
    assert connector_type_key(DIRECTION_SINK) == SINK_TYPE_KEY
    assert connector_field_key(DIRECTION_SOURCE, "uri") == "source.uri"
    assert connector_field_key(DIRECTION_SINK, "uri") == "sink.uri"


def test_connector_direction_helpers_reject_unknown_values() -> None:
    with pytest.raises(ValueError, match="connector direction"):
        connector_type_key("dataset")
    with pytest.raises(ValueError, match="field suffix"):
        connector_field_key(DIRECTION_SOURCE, ".uri")


def test_connector_field_requirements_are_mece() -> None:
    source_types = {item.connector_type for item in source_field_requirements()}
    sink_types = {item.connector_type for item in sink_field_requirements()}

    assert len(source_types) == len(source_field_requirements())
    assert len(sink_types) == len(sink_field_requirements())
    assert "object_store" not in source_types
    assert "object_store" not in sink_types
    assert "redis" in source_types
    assert "redis" not in sink_types
    assert set(object_store_connector_kinds()).issubset(source_types)
    assert set(object_store_connector_kinds()).issubset(sink_types)


def test_connector_field_requirement_messages_are_canonical() -> None:
    requirement = next(
        item for item in source_field_requirements() if item.connector_type == CONNECTOR_KAFKA
    )

    assert (
        requirement.any_message(direction="source")
        == "source.params or source.uri is required when source.type=kafka"
    )


def test_policy_registry_type_enums_follow_connector_semantics() -> None:
    source_type_key = DEFAULT_METADATA_REGISTRY.get_key(SOURCE_TYPE_KEY)
    sink_type_key = DEFAULT_METADATA_REGISTRY.get_key(SINK_TYPE_KEY)

    assert source_type_key is not None
    assert sink_type_key is not None
    assert set(source_type_key.enum) == set(source_connector_types())
    assert set(sink_type_key.enum) == set(sink_connector_types())


def test_policy_registry_declares_connector_requirement_keys() -> None:
    required_keys = set()
    for requirement in source_field_requirements() + sink_field_requirements():
        required_keys.update(requirement.required_fields)
        required_keys.update(requirement.any_fields)

    missing = sorted(key for key in required_keys if DEFAULT_METADATA_REGISTRY.get_key(key) is None)

    assert missing == []
