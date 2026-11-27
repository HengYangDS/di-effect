"""FTP byte-stream IO helpers.

Responsibility: Read and write FTP-backed byte payloads.
Usage: Use when connector surfaces already know the FTP resource URI.
Boundary: Client resolution lives in the sibling client module.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from io import BytesIO

from di_effect_adapters.storage.object_store import coerce_object_payload_bytes
from di_effect_core.optional.core import require_callable
from di_effect_data.io.connectors.network.ftp.client import resolve_ftp_client

# ============================================================================
# Public API
# ============================================================================


def read_ftp_object(
    uri: str,
    *,
    params: Mapping[str, object] | None = None,
    ftp_class: object | None = None,
) -> bytes:
    """Read bytes from an FTP path."""
    active_params = dict(params or {})
    ftp, path = resolve_ftp_client(uri, params=active_params, ftp_class=ftp_class)
    chunks = []

    def _collector(chunk: bytes) -> None:
        chunks.append(chunk)

    retr = getattr(ftp, "retrbinary", None)
    retr = require_callable(retr, message="ftp retrbinary not found")
    retr("RETR " + path, _collector)
    quitter = getattr(ftp, "quit", None)
    if callable(quitter):
        quitter()
    return b"".join(chunks)


def write_ftp_object(
    uri: str,
    data: object,
    *,
    params: Mapping[str, object],
    ftp_class: object | None,
) -> int:
    """Write bytes to an FTP path."""
    ftp, path = resolve_ftp_client(uri, params=params, ftp_class=ftp_class)
    payload = coerce_object_payload_bytes(data)
    stor = getattr(ftp, "storbinary", None)
    stor = require_callable(stor, message="ftp storbinary not found")
    stor("STOR " + path, BytesIO(payload))
    quitter = getattr(ftp, "quit", None)
    if callable(quitter):
        quitter()
    return len(payload)
