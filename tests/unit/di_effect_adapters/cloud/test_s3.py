"""Tests for di_effect_adapters.cloud.s3."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_adapters.cloud.s3 as s3_module
from di_effect_adapters.object_store import parse_object_store_uri
from di_effect_adapters.cloud.s3 import read_s3_object
from di_effect_adapters.cloud.s3 import write_s3_object

# ============================================================================
# Helpers
# ============================================================================


class FakeBody:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        return self.payload


class FakeClient:
    def __init__(self, payload=b'data'):
        self.payload = payload
        self.put_calls = []

    def get_object(self, Bucket, Key):  # noqa: N803 - S3-style args
        return {'Body': FakeBody(self.payload)}

    def put_object(self, Bucket, Key, Body):  # noqa: N803 - S3-style args
        self.put_calls.append((Bucket, Key, Body))


class FakeSession:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.client_calls = []

    def client(self, service_name, **kwargs):
        self.client_calls.append((service_name, kwargs))
        return FakeClient()


class FakeBoto3:
    Session = FakeSession


# ============================================================================
# Tests
# ============================================================================


def test_parse_s3_uri():
    assert parse_object_store_uri('s3://bucket/key', scheme='s3') == ('bucket', 'key')
    with pytest.raises(ValueError):
        parse_object_store_uri('http://bucket/key', scheme='s3')
    with pytest.raises(ValueError):
        parse_object_store_uri('s3://bucket/', scheme='s3')


def test_read_write_s3_object_with_client():
    client = FakeClient(payload=b'hello')
    payload = read_s3_object('s3://bucket/key', client=client)
    assert payload == b'hello'
    size = write_s3_object('s3://bucket/key', 'world', client=client)
    assert size == 5
    assert client.put_calls == [('bucket', 'key', b'world')]


def test_read_s3_object_builds_client_from_params():
    payload = read_s3_object(
        's3://bucket/key',
        params={
            'aws_access_key_id': 'access',
            'aws_secret_access_key': 'secret',
            'aws_region': 'us-east-1',
            'endpoint_url': 'http://localhost',
        },
        boto3_module=FakeBoto3,
    )
    assert payload == b'data'


def test_write_s3_object_coerces_bytes_types():
    client = FakeClient(payload=b'hi')
    size = write_s3_object('s3://bucket/key', bytearray(b'bin'), client=client)
    assert size == 3
    assert client.put_calls == [('bucket', 'key', b'bin')]


def test_write_s3_object_rejects_invalid_payload():
    with pytest.raises(TypeError):
        write_s3_object('s3://bucket/key', 123, client=FakeClient())


def test_resolve_s3_client_without_endpoint(monkeypatch):
    calls = []

    def _fake_create(service_name, **kwargs):
        calls.append((service_name, kwargs))
        return FakeClient()

    monkeypatch.setattr(s3_module, 'create_boto3_client', _fake_create)
    client = s3_module._resolve_s3_client(
        {
            'aws_access_key_id': 'access',
            'aws_secret_access_key': 'secret',
        },
        client=None,
        boto3_module=FakeBoto3,
    )
    assert isinstance(client, FakeClient)
    assert calls
    assert calls[0][0] == 's3'
