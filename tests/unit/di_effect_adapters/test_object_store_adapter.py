"""Tests for di_effect_adapters.storage.object_store."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.storage.object_store import coerce_object_payload_bytes
from di_effect_adapters.storage.object_store import parse_object_store_uri
from di_effect_adapters.storage.object_store import read_object_payload_bytes

# ============================================================================
# Fakes
# ============================================================================


class FakeBody:
    def __init__(self, payload: object) -> None:
        self._payload = payload

    def read(self) -> object:
        return self._payload


# ============================================================================
# Tests
# ============================================================================


def test_parse_object_store_uri() -> None:
    assert parse_object_store_uri("s3://bucket/key", scheme="s3") == ("bucket", "key")


def test_parse_object_store_uri_rejects_invalid_values() -> None:
    with pytest.raises(ValueError):
        parse_object_store_uri("http://bucket/key", scheme="s3")
    with pytest.raises(ValueError):
        parse_object_store_uri("s3://bucket/", scheme="s3")
    with pytest.raises(ValueError):
        parse_object_store_uri("s3://bucket/key", scheme=" ")


def test_coerce_object_payload_bytes() -> None:
    assert coerce_object_payload_bytes(b"bytes") == b"bytes"
    assert coerce_object_payload_bytes(bytearray(b"data")) == b"data"
    assert coerce_object_payload_bytes(memoryview(b"view")) == b"view"
    assert coerce_object_payload_bytes("text") == b"text"


def test_coerce_object_payload_bytes_rejects_invalid_payload() -> None:
    with pytest.raises(TypeError):
        coerce_object_payload_bytes(123)


def test_read_object_payload_bytes() -> None:
    assert read_object_payload_bytes(FakeBody(b"data")) == b"data"
    assert read_object_payload_bytes("value") == b"value"


def test_parse_object_store_uri_keeps_query_and_fragment_in_key() -> None:
    assert parse_object_store_uri("s3://bucket/a/b?c=d#e", scheme="s3") == (
        "bucket",
        "a/b?c=d#e",
    )
