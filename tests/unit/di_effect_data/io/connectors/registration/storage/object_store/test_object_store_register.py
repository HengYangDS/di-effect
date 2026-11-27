"""Tests for object-store connector registration."""

# ============================================================================
# Imports
# ============================================================================

from io import BytesIO
from typing import Literal
from typing import Self

import pytest

from di_effect_data.io.connectors.registration.storage.object_store.register import (
    register_object_store_io,
)
from di_effect_data.io.connectors.semantics import object_store_connector_kinds
from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Private Helpers
# ============================================================================


class _FakeBody:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload


class _FakeS3Client:
    def __init__(self, store: dict[tuple[str, str], bytes]) -> None:
        self.store = store

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, object]:  # noqa: N803
        return {"Body": _FakeBody(self.store[(Bucket, Key)])}

    def put_object(self, *, Bucket: str, Key: str, Body: bytes) -> None:  # noqa: N803
        self.store[(Bucket, Key)] = Body


class _FakeOssObject:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload


class _FakeOssBucket:
    def __init__(self, store: dict[str, bytes]) -> None:
        self.store = store

    def get_object(self, key: str) -> _FakeOssObject:
        return _FakeOssObject(self.store[key])

    def put_object(self, key: str, payload: bytes) -> None:
        self.store[key] = payload


class _FakeFTP:
    store: dict[str, bytes] = {}

    def connect(self, host: str, port: int, timeout: object = None) -> None:
        self._host = host
        self._port = port
        self._timeout = timeout

    def login(self, user: object = None, passwd: object = None) -> None:
        self._user = user
        self._passwd = passwd

    def set_pasv(self, passive: bool) -> None:
        self._passive = passive

    def retrbinary(self, cmd: str, callback: object) -> None:
        key = cmd.split(" ", 1)[1]
        callback(self.store[key])

    def storbinary(self, cmd: str, fileobj: object) -> None:
        key = cmd.split(" ", 1)[1]
        self.store[key] = fileobj.read()

    def quit(self) -> None:
        return None


class _MemoryHandle:
    def __init__(self, store: dict[str, bytes], path: str, mode: str) -> None:
        self._store = store
        self._path = path
        self._mode = mode
        self._buffer = BytesIO(store.get(path, b"") if "r" in mode else b"")

    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> Literal[False]:
        if "w" in self._mode:
            self._store[self._path] = self._buffer.getvalue()
        return False

    def read(self) -> bytes:
        return self._buffer.getvalue()

    def write(self, payload: bytes) -> int:
        return self._buffer.write(payload)


class _FakeSftpClient:
    def __init__(self) -> None:
        self.store: dict[str, bytes] = {}

    def open(self, path: str, mode: str) -> _MemoryHandle:
        return _MemoryHandle(self.store, path, mode)

    def close(self) -> None:
        return None


# ============================================================================
# Tests
# ============================================================================


def test_object_store_io_roundtrip() -> None:
    s3_store = {("bucket", "orders.csv"): b"order_id,amount\n1,10\n"}
    oss_store: dict[str, bytes] = {}
    ftp_store: dict[str, bytes] = {}
    _FakeFTP.store = ftp_store
    sftp_client = _FakeSftpClient()

    manager = IOManager()
    register_object_store_io(
        manager,
        s3_client=_FakeS3Client(s3_store),
        oss_bucket=_FakeOssBucket(oss_store),
        ftp_class=_FakeFTP,
        sftp_client=sftp_client,
    )

    payload = manager.read(
        {
            "source.type": "s3",
            "source.uri": "s3://bucket/orders.csv",
            "source.format": "csv",
            "source.params": {"infer_types": True},
        }
    )
    assert payload[0]["order_id"] == 1

    written = manager.write(
        {
            "sink.type": "oss",
            "sink.uri": "oss://warehouse/orders.json",
            "sink.format": "json",
        },
        b"[]",
    )
    assert written == 2
    assert oss_store["orders.json"] == b"[]"

    ftp_written = manager.write(
        {
            "sink.type": "ftp",
            "sink.uri": "ftp://user:pass@localhost/orders.json",
            "sink.format": "json",
        },
        b"{}",
    )
    assert ftp_written == 2
    assert ftp_store["orders.json"] == b"{}"

    sftp_written = manager.write(
        {
            "sink.type": "sftp",
            "sink.uri": "sftp://localhost/orders.json",
            "sink.format": "json",
        },
        [{"ok": True}],
    )
    assert sftp_written == 1
    assert sftp_client.store["orders.json"] == b'[\n  {\n    "ok": true\n  }\n]'
    assert manager.read(
        {
            "source.type": "sftp",
            "source.uri": "sftp://localhost/orders.json",
            "source.format": "json",
        }
    ) == [{"ok": True}]


def test_register_object_store_io_uses_canonical_connector_kinds() -> None:
    manager = IOManager()
    register_object_store_io(manager)

    for connector_type in object_store_connector_kinds():
        with pytest.raises(ValueError, match="source.uri"):
            manager.read({"source.type": connector_type})
        with pytest.raises(ValueError, match="sink.uri"):
            manager.write({"sink.type": connector_type}, b"")


def test_register_object_store_io_jsonl_roundtrip() -> None:
    s3_store = {("bucket", "orders.jsonl"): b'{"order_id": 1}\n{"order_id": 2}\n'}
    manager = IOManager()
    register_object_store_io(
        manager,
        s3_client=_FakeS3Client(s3_store),
    )
    rows = manager.read(
        {
            "source.type": "s3",
            "source.uri": "s3://bucket/orders.jsonl",
            "source.format": "jsonl",
        }
    )
    assert rows[1]["order_id"] == 2

    written = manager.write(
        {
            "sink.type": "s3",
            "sink.uri": "s3://bucket/orders_out.jsonl",
            "sink.format": "jsonl",
        },
        rows,
    )
    assert written == 2
    assert ("bucket", "orders_out.jsonl") in s3_store
    payload = s3_store[("bucket", "orders_out.jsonl")]
    assert payload.count(b"\n") == 1
    assert (
        manager.write(
            {
                "sink.type": "s3",
                "sink.uri": "s3://bucket/orders_canonical.jsonl",
                "sink.format": "jsonl",
            },
            [{"b": 2, "a": 1}],
        )
        == 1
    )
    assert s3_store[("bucket", "orders_canonical.jsonl")] == b'{"a":1,"b":2}'
