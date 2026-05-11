"""Fake S3 client and IO helpers for the hybrid storage example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.connectors.registration.database.rdbms.register import register_rdbms_io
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
        """Return the stored payload for one fake object body."""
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


def _build_io_manager(s3_store: object) -> IOManager:
    """Build io manager."""
    return build_io_manager(
        lambda manager: register_object_store_io(
            manager,
            s3_client=_FakeS3Client(s3_store),
        ),
        register_rdbms_io,
    )
