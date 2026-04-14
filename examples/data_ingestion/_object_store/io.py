"""IO helpers for the object store example."""

# ============================================================================
# Imports
# ============================================================================

from typing import ClassVar
from typing import Dict

from di_effect_data.io_runtime import IOManager
from di_effect_data.dataeng.io_connectors.registry import register_object_store_io

# ============================================================================
# Helpers
# ============================================================================


class _FakeBody:
    """Private fake Body."""

    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload


class _FakeS3Client:
    """Private fake S3 Client."""

    def __init__(self, store):
        self.store = store

    def get_object(self, *, Bucket, Key):  # noqa: N803 - S3-style args
        return {'Body': _FakeBody(self.store[(Bucket, Key)])}

    def put_object(self, *, Bucket, Key, Body):  # noqa: N803 - S3-style args
        self.store[(Bucket, Key)] = Body


class _FakeOssObject:
    """Private fake Oss Object."""

    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload


class _FakeOssBucket:
    """Private fake Oss Bucket."""

    def __init__(self, store):
        self.store = store

    def get_object(self, key):
        return _FakeOssObject(self.store[key])

    def put_object(self, key, payload):
        self.store[key] = payload


class _FakeFTP:
    """Private fake F T P."""

    store: ClassVar[Dict[str, bytes]] = {}

    def connect(self, host, port, timeout=None):
        self._host = host
        self._port = port
        self._timeout = timeout

    def login(self, user=None, passwd=None):
        self._user = user
        self._passwd = passwd

    def retrbinary(self, cmd, callback):
        key = cmd.split(' ', 1)[1]
        callback(self.store[key])

    def storbinary(self, cmd, fileobj):
        key = cmd.split(' ', 1)[1]
        self.store[key] = fileobj.read()

    def quit(self):
        return None


def _build_io_manager(s3_store, oss_store, ftp_store) -> IOManager:
    """Build io manager."""
    _FakeFTP.store = ftp_store
    manager = IOManager()
    register_object_store_io(
        manager,
        s3_client=_FakeS3Client(s3_store),
        oss_bucket=_FakeOssBucket(oss_store),
        ftp_class=_FakeFTP,
    )
    return manager
