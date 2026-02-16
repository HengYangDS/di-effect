"""Tests for di_effect_cloud.s3."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_cloud.s3 import parse_s3_uri
from di_effect_cloud.s3 import read_s3_object
from di_effect_cloud.s3 import write_s3_object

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

    def get_object(self, Bucket, Key):  # noqa: N803
        return {'Body': FakeBody(self.payload)}

    def put_object(self, Bucket, Key, Body):  # noqa: N803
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
    assert parse_s3_uri('s3://bucket/key') == ('bucket', 'key')
    with pytest.raises(ValueError):
        parse_s3_uri('http://bucket/key')
    with pytest.raises(ValueError):
        parse_s3_uri('s3://bucket/')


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
