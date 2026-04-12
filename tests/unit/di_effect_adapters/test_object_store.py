"""Tests for di_effect_adapters.object_store."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.object_store import coerce_object_payload_bytes
from di_effect_adapters.object_store import parse_object_store_uri
from di_effect_adapters.object_store import read_object_payload_bytes

# ============================================================================
# Helpers
# ============================================================================


class FakeBody:
    def __init__(self, payload):
        self._payload = payload

    def read(self):
        return self._payload


# ============================================================================
# Tests
# ============================================================================


def test_parse_object_store_uri():
    assert parse_object_store_uri('s3://bucket/key', scheme='s3') == ('bucket', 'key')


def test_parse_object_store_uri_rejects_invalid_values():
    with pytest.raises(ValueError):
        parse_object_store_uri('http://bucket/key', scheme='s3')
    with pytest.raises(ValueError):
        parse_object_store_uri('s3://bucket/', scheme='s3')
    with pytest.raises(ValueError):
        parse_object_store_uri('s3://bucket/key', scheme=' ')


def test_coerce_object_payload_bytes():
    assert coerce_object_payload_bytes(b'bytes') == b'bytes'
    assert coerce_object_payload_bytes(bytearray(b'data')) == b'data'
    assert coerce_object_payload_bytes(memoryview(b'view')) == b'view'
    assert coerce_object_payload_bytes('text') == b'text'


def test_coerce_object_payload_bytes_rejects_invalid_payload():
    with pytest.raises(TypeError):
        coerce_object_payload_bytes(123)


def test_read_object_payload_bytes():
    assert read_object_payload_bytes(FakeBody(b'data')) == b'data'
    assert read_object_payload_bytes('value') == b'value'
