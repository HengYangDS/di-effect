"""Tests for di_effect_adapters.storage.s3."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_adapters.storage.s3 as s3_module
from di_effect_adapters.storage.object_store import parse_object_store_uri
from di_effect_adapters.storage.s3 import read_s3_object
from di_effect_adapters.storage.s3 import write_s3_object

# ============================================================================
# Fakes
# ============================================================================


class FakeBody:
    def __init__(self, payload: object) -> None:
        self.payload = payload

    def read(self) -> object:
        return self.payload


class FakeClient:
    def __init__(self, payload: object = b"data") -> None:
        self.payload = payload
        self.put_calls = []

    def get_object(self, Bucket: object, Key: object) -> object:  # noqa: N803 - S3-style args
        return {"Body": FakeBody(self.payload)}

    def put_object(self, Bucket: object, Key: object, Body: object) -> None:  # noqa: N803 - S3-style args
        self.put_calls.append((Bucket, Key, Body))


class FakeSession:
    def __init__(self, **kwargs: object) -> None:
        self.kwargs = kwargs
        self.client_calls = []

    def client(self, service_name: object, **kwargs: object) -> object:
        self.client_calls.append((service_name, kwargs))
        return FakeClient()


class FakeBoto3:
    Session = FakeSession


# ============================================================================
# Tests
# ============================================================================


def test_parse_s3_uri() -> None:
    assert parse_object_store_uri("s3://bucket/key", scheme="s3") == ("bucket", "key")
    with pytest.raises(ValueError):
        parse_object_store_uri("http://bucket/key", scheme="s3")
    with pytest.raises(ValueError):
        parse_object_store_uri("s3://bucket/", scheme="s3")


def test_read_write_s3_object_with_client() -> None:
    client = FakeClient(payload=b"hello")
    payload = read_s3_object("s3://bucket/key", client=client)
    assert payload == b"hello"
    size = write_s3_object("s3://bucket/key", "world", client=client)
    assert size == 5
    assert client.put_calls == [("bucket", "key", b"world")]


def test_read_s3_object_builds_client_from_params() -> None:
    payload = read_s3_object(
        "s3://bucket/key",
        params={
            "aws_access_key_id": "access",
            "aws_secret_access_key": "secret",
            "aws_region": "us-east-1",
            "endpoint_url": "http://localhost",
        },
        boto3_module=FakeBoto3,
    )
    assert payload == b"data"


def test_write_s3_object_coerces_bytes_types() -> None:
    client = FakeClient(payload=b"hi")
    size = write_s3_object("s3://bucket/key", bytearray(b"bin"), client=client)
    assert size == 3
    assert client.put_calls == [("bucket", "key", b"bin")]


def test_write_s3_object_rejects_invalid_payload() -> None:
    with pytest.raises(TypeError):
        write_s3_object("s3://bucket/key", 123, client=FakeClient())


def test_resolve_s3_client_without_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def _fake_create(service_name: object, **kwargs: object) -> object:
        calls.append((service_name, kwargs))
        return FakeClient()

    monkeypatch.setattr(s3_module, "create_boto3_client", _fake_create)
    client = s3_module._resolve_s3_client(
        {
            "aws_access_key_id": "access",
            "aws_secret_access_key": "secret",
        },
        client=None,
        boto3_module=FakeBoto3,
    )
    assert isinstance(client, FakeClient)
    assert calls
    assert calls[0][0] == "s3"
