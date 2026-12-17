"""Tests for di_effect_adapters.storage.sftp."""

# ============================================================================
# Imports
# ============================================================================

from io import BytesIO
from typing import Literal
from typing import Self

import pytest

from di_effect_adapters.storage.sftp import read_sftp_object
from di_effect_adapters.storage.sftp import write_sftp_object

# ============================================================================
# Private Helpers
# ============================================================================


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
        self.closed = False

    def open(self, path: str, mode: str) -> _MemoryHandle:
        return _MemoryHandle(self.store, path, mode)

    def close(self) -> None:
        self.closed = True


class _FakeTransport:
    last_instance = None

    def __init__(self, endpoint: object) -> None:
        self.endpoint = endpoint
        self.connected = []
        self.closed = False
        _FakeTransport.last_instance = self

    def connect(self, **kwargs: object) -> None:
        self.connected.append(kwargs)

    def close(self) -> None:
        self.closed = True


class _FakeParamiko:
    client = _FakeSftpClient()
    Transport = _FakeTransport

    class SFTPClient:
        @staticmethod
        def from_transport(_transport: object) -> _FakeSftpClient:
            return _FakeParamiko.client


# ============================================================================
# Tests
# ============================================================================


def test_sftp_roundtrip_with_explicit_client() -> None:
    client = _FakeSftpClient()
    written = write_sftp_object("sftp://localhost/path/file.txt", b"hello", client=client)
    data = read_sftp_object("sftp://localhost/path/file.txt", client=client)

    assert written == 5
    assert data == b"hello"
    assert client.closed


def test_sftp_resolves_paramiko_transport() -> None:
    _FakeParamiko.client = _FakeSftpClient()
    _FakeParamiko.client.store["orders.csv"] = b"id\n1\n"

    data = read_sftp_object(
        "sftp://user:pass@example.com:2222/orders.csv",
        paramiko_module=_FakeParamiko,
    )

    assert data == b"id\n1\n"
    transport = _FakeTransport.last_instance
    assert transport.endpoint == ("example.com", 2222)
    assert transport.connected == [{"username": "user", "password": "pass"}]
    assert transport.closed


def test_sftp_rejects_non_sftp_uri() -> None:
    with pytest.raises(ValueError, match="sftp://"):
        read_sftp_object("ftp://example.com/file.txt", client=_FakeSftpClient())


def test_sftp_reports_a_missing_transport_factory() -> None:
    class _NoTransport:
        SFTPClient = _FakeParamiko.SFTPClient

    with pytest.raises(TypeError, match="paramiko Transport factory not found"):
        read_sftp_object("sftp://example.com/orders.csv", paramiko_module=_NoTransport)


def test_sftp_closes_transport_when_connect_fails() -> None:
    class _FailingTransport(_FakeTransport):
        def connect(self, **kwargs: object) -> None:
            raise RuntimeError("auth failed")

    class _Paramiko:
        Transport = _FailingTransport

        class SFTPClient:
            @staticmethod
            def from_transport(_transport: object) -> _FakeSftpClient:
                return _FakeSftpClient()

    with pytest.raises(RuntimeError, match="auth failed"):
        read_sftp_object("sftp://example.com/orders.csv", paramiko_module=_Paramiko)

    assert _FailingTransport.last_instance.closed


def test_sftp_closes_transport_when_opening_client_fails() -> None:
    class _BrokenSftpClient:
        @staticmethod
        def from_transport(_transport: object) -> object:
            raise RuntimeError("open failed")

    class _Paramiko:
        Transport = _FakeTransport
        SFTPClient = _BrokenSftpClient

    with pytest.raises(RuntimeError, match="open failed"):
        read_sftp_object("sftp://example.com/orders.csv", paramiko_module=_Paramiko)

    assert _FakeTransport.last_instance.closed
