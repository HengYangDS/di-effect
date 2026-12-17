"""Tests for di_effect_adapters.storage.ftp."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.storage.ftp import read_ftp_object
from di_effect_adapters.storage.ftp import write_ftp_object

# ============================================================================
# Private Helpers
# ============================================================================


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


# ============================================================================
# Tests
# ============================================================================


def test_read_ftp_object_uses_stub() -> None:
    _FakeFTP.store = {"file.txt": b"hello"}
    data = read_ftp_object("ftp://user:pass@localhost/file.txt", ftp_class=_FakeFTP)
    assert data == b"hello"


def test_read_ftp_object_connects_with_normalized_settings() -> None:
    class _StubFTP:
        last_instance = None

        def __init__(self) -> None:
            self.calls: list[tuple[object, ...]] = []
            _StubFTP.last_instance = self

        def connect(self, host: str, port: int, timeout: object = None) -> None:
            self.calls.append(("connect", host, port, timeout))

        def login(self, user: object = None, passwd: object = None) -> None:
            self.calls.append(("login", user, passwd))

        def set_pasv(self, passive: bool) -> None:
            self.calls.append(("passive", passive))

        def retrbinary(self, cmd: str, callback: object) -> None:
            self.calls.append(("retrbinary", cmd))
            callback(b"data")

    data = read_ftp_object(
        "ftp://user:pass@localhost:2121/path/file.txt",
        params={"passive": True, "timeout_s": 5},
        ftp_class=_StubFTP,
    )
    assert data == b"data"
    ftp = _StubFTP.last_instance
    assert ("connect", "localhost", 2121, 5.0) in ftp.calls
    assert ("login", "user", "pass") in ftp.calls
    assert ("passive", True) in ftp.calls
    assert ("retrbinary", "RETR path/file.txt") in ftp.calls


def test_read_ftp_object_requires_path() -> None:
    with pytest.raises(ValueError, match="path"):
        read_ftp_object("ftp://localhost", ftp_class=object)


def test_read_ftp_object_requires_retrbinary() -> None:
    class _NoRetr:
        def connect(self, host: str, port: int, timeout: object = None) -> None:
            return None

        def login(self, user: object = None, passwd: object = None) -> None:
            return None

    with pytest.raises(AttributeError, match="retrbinary"):
        read_ftp_object("ftp://localhost/file.txt", ftp_class=_NoRetr)


def test_read_ftp_object_rejects_non_ftp() -> None:
    with pytest.raises(ValueError, match="ftp uri must start with ftp://"):
        read_ftp_object("http://example.com/file.txt", ftp_class=_FakeFTP)


def test_write_ftp_object_stores_payload_and_quits() -> None:
    class _RecordingFTP(_FakeFTP):
        quits = 0

        def quit(self) -> None:
            _RecordingFTP.quits += 1

    _FakeFTP.store = {}
    written = write_ftp_object(
        "ftp://localhost/out/file.txt", "héllo", params={}, ftp_class=_RecordingFTP
    )
    assert written == len("héllo".encode())
    assert _FakeFTP.store == {"out/file.txt": "héllo".encode()}
    assert _RecordingFTP.quits == 1


def test_read_ftp_object_uses_a_given_instance() -> None:
    instance = _FakeFTP()
    _FakeFTP.store = {"file.txt": b"kept"}
    assert read_ftp_object("ftp://localhost/file.txt", ftp_class=instance) == b"kept"


def test_read_ftp_object_quits_when_read_fails() -> None:
    quits = []

    class _FailingFTP(_FakeFTP):
        def retrbinary(self, cmd: str, callback: object) -> None:
            raise RuntimeError("read failed")

        def quit(self) -> None:
            quits.append(1)

    with pytest.raises(RuntimeError, match="read failed"):
        read_ftp_object("ftp://localhost/file.txt", ftp_class=_FailingFTP)

    assert quits == [1]


def test_write_ftp_object_quits_when_store_fails() -> None:
    quits = []

    class _FailingFTP(_FakeFTP):
        def storbinary(self, cmd: str, fileobj: object) -> None:
            raise RuntimeError("write failed")

        def quit(self) -> None:
            quits.append(1)

    with pytest.raises(RuntimeError, match="write failed"):
        write_ftp_object("ftp://localhost/out/file.txt", b"x", params={}, ftp_class=_FailingFTP)

    assert quits == [1]
