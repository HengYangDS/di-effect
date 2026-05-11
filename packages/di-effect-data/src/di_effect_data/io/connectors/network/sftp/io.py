"""SFTP byte-stream IO helpers.

Responsibility: Read and write SFTP-backed byte payloads.
Usage: Use when connector surfaces already know the SFTP resource URI.
Boundary: Client resolution lives in the sibling client module.
"""

# ============================================================================
# Imports
# ============================================================================

from io import BytesIO
from typing import Mapping
from typing import Optional

from di_effect_adapters.storage.object_store import coerce_object_payload_bytes
from di_effect_core.optional.core import require_callable
from di_effect_data.io.connectors.network.sftp.client import resolve_sftp_client

# ============================================================================
# Public API
# ============================================================================


def read_sftp_object(
    uri: str,
    *,
    params: Optional[Mapping[str, object]] = None,
    client: Optional[object] = None,
    paramiko_module: Optional[object] = None,
) -> bytes:
    """Read bytes from an SFTP path."""
    sftp, path, transport = resolve_sftp_client(
        uri,
        params=dict(params or {}),
        client=client,
        paramiko_module=paramiko_module,
    )
    try:
        opener = getattr(sftp, 'open', None)
        if callable(opener):
            with opener(path, 'rb') as handle:
                return handle.read()
        buffer = BytesIO()
        getfo = getattr(sftp, 'getfo', None)
        getfo = require_callable(getfo, message='sftp getfo not found')
        getfo(path, buffer)
        return buffer.getvalue()
    finally:
        _close_sftp_resources(sftp, transport)


def write_sftp_object(
    uri: str,
    data: object,
    *,
    params: Optional[Mapping[str, object]] = None,
    client: Optional[object] = None,
    paramiko_module: Optional[object] = None,
) -> int:
    """Write bytes to an SFTP path."""
    sftp, path, transport = resolve_sftp_client(
        uri,
        params=dict(params or {}),
        client=client,
        paramiko_module=paramiko_module,
    )
    payload = coerce_object_payload_bytes(data)
    try:
        opener = getattr(sftp, 'open', None)
        if callable(opener):
            with opener(path, 'wb') as handle:
                handle.write(payload)
        else:
            putfo = getattr(sftp, 'putfo', None)
            putfo = require_callable(putfo, message='sftp putfo not found')
            putfo(BytesIO(payload), path)
    finally:
        _close_sftp_resources(sftp, transport)
    return len(payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _close_sftp_resources(sftp: object, transport: Optional[object]) -> None:
    """Close SFTP client and owned transport when available."""
    closer = getattr(sftp, 'close', None)
    if callable(closer):
        closer()
    if transport is not None:
        transport_closer = getattr(transport, 'close', None)
        if callable(transport_closer):
            transport_closer()
