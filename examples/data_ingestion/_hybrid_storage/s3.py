"""Fake S3 client and IO helpers for the hybrid storage example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io_runtime import IOManager
from di_effect_data.dataeng.io_connectors.registry import register_object_store_io
from di_effect_data.dataeng.io_connectors.registry import register_rdbms_io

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


def _build_io_manager(s3_store) -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_object_store_io(manager, s3_client=_FakeS3Client(s3_store))
    register_rdbms_io(manager)
    return manager
