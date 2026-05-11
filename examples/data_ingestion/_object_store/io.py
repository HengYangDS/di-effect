"""IO helpers for the object store example."""

# ============================================================================
# Imports
# ============================================================================

from typing import ClassVar
from typing import Dict

from di_effect_data.io.connectors.registration.storage.object_store.register import (
    register_object_store_io,
)
from di_effect_data.io.runtime.manager import IOManager
from examples._runtime.io import build_io_manager

# ============================================================================
# Private Helpers
# ============================================================================


class _FakeBody:
    """Private fake Body."""

    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        """Return the stored payload for one fake S3 body."""
        return self._payload


class _FakeS3Client:
    """Private fake S3 Client."""

    def __init__(self, store: object) -> None:
        self.store = store

    def get_object(self, *, Bucket: object, Key: object) -> object:  # noqa: N803 - S3-style args
        """Return one fake S3 object response for the requested bucket/key pair."""
        return {'Body': _FakeBody(self.store[(Bucket, Key)])}

    def put_object(self, *, Bucket: object, Key: object, Body: object) -> None:  # noqa: N803 - S3-style args
        """Persist one fake S3 object payload into the in-memory store."""
        self.store[(Bucket, Key)] = Body


class _FakeOssObject:
    """Private fake Oss Object."""

    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        """Return the stored payload for one fake OSS object."""
        return self._payload


class _FakeOssBucket:
    """Private fake Oss Bucket."""

    def __init__(self, store: object) -> None:
        self.store = store

    def get_object(self, key: object) -> object:
        """Return one fake OSS object for the requested key."""
        return _FakeOssObject(self.store[key])

    def put_object(self, key: object, payload: object) -> None:
        """Persist one fake OSS payload into the in-memory store."""
        self.store[key] = payload


class _FakeFTP:
    """Private fake F T P."""

    store: ClassVar[Dict[str, bytes]] = {}

    def connect(self, host: object, port: object, timeout: object = None) -> None:
        """Record the requested FTP connection settings for subsequent assertions."""
        self._host = host
        self._port = port
        self._timeout = timeout

    def login(self, user: object = None, passwd: object = None) -> None:
        """Record the requested FTP credentials on the fake client."""
        self._user = user
        self._passwd = passwd

    def retrbinary(self, cmd: object, callback: object) -> None:
        """Read one fake FTP object and stream it through the callback."""
        key = cmd.split(' ', 1)[1]
        callback(self.store[key])

    def storbinary(self, cmd: object, fileobj: object) -> None:
        """Store one uploaded fake FTP payload from the provided file object."""
        key = cmd.split(' ', 1)[1]
        self.store[key] = fileobj.read()

    def quit(self) -> None:
        """Close the fake FTP session without any side effects."""
        return


def _build_io_manager(s3_store: object, oss_store: object, ftp_store: object) -> IOManager:
    """Build io manager."""
    _FakeFTP.store = ftp_store
    return build_io_manager(
        lambda manager: register_object_store_io(
            manager,
            s3_client=_FakeS3Client(s3_store),
            oss_bucket=_FakeOssBucket(oss_store),
            ftp_class=_FakeFTP,
        )
    )
