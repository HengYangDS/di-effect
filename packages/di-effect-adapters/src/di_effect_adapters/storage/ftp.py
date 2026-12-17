"""FTP object helpers for di-effect (standard-library client).

Responsibility: Connect to an FTP server and read or write one object by URI.
Usage: Import to read or write bytes at an FTP path; pass `ftp_class` to supply the client.
Boundary: No payload decoding; FTP is kept for interoperability, prefer SFTP in new code.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from io import BytesIO
from typing import cast
from urllib.parse import urlparse

from di_effect_adapters.storage.object_store import coerce_object_payload_bytes
from di_effect_core.normalize.numbers import normalize_float
from di_effect_core.normalize.numbers import normalize_int
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable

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
    ftp, path = _resolve_ftp_client(uri, params=active_params, ftp_class=ftp_class)
    chunks = []

    def _collector(chunk: bytes) -> None:
        chunks.append(chunk)

    try:
        retr = getattr(ftp, "retrbinary", None)
        retr = require_callable(retr, message="ftp retrbinary not found")
        retr("RETR " + path, _collector)
        return b"".join(chunks)
    finally:
        _quit_ftp_client(ftp)


def write_ftp_object(
    uri: str,
    data: object,
    *,
    params: Mapping[str, object],
    ftp_class: object | None,
) -> int:
    """Write bytes to an FTP path."""
    ftp, path = _resolve_ftp_client(uri, params=params, ftp_class=ftp_class)
    payload = coerce_object_payload_bytes(data)
    try:
        stor = getattr(ftp, "storbinary", None)
        stor = require_callable(stor, message="ftp storbinary not found")
        stor("STOR " + path, BytesIO(payload))
        return len(payload)
    finally:
        _quit_ftp_client(ftp)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_ftp_client(  # noqa: C901
    uri: str,
    *,
    params: Mapping[str, object],
    ftp_class: object | None,
) -> tuple[object, str]:
    """Resolve an FTP client and normalized path."""
    parsed = urlparse(normalize_non_empty_str(uri, field="ftp uri"))
    if parsed.scheme != "ftp":
        raise ValueError("ftp uri must start with ftp://")
    host = parsed.hostname or params.get("host")
    if not host:
        raise ValueError("ftp host is required")
    host_value = str(host)
    port = parsed.port or params.get("port") or 21
    username = parsed.username or params.get("username") or params.get("user")
    password = parsed.password or params.get("password")
    username_value = str(username) if username else None
    password_value = str(password) if password else None
    timeout = params.get("timeout_s")
    passive = params.get("passive")
    ftp_cls: object = ftp_class
    if ftp_cls is None:
        import ftplib  # nosec B402

        # FTP support is retained for interoperability; prefer SFTP in new code.

        ftp_cls = ftplib.FTP  # noqa: S321
    ftp = _build_ftp_client(ftp_cls)
    connector = getattr(ftp, "connect", None)
    if callable(connector):
        if timeout is not None:
            connector(host_value, normalize_int(port, default=21), timeout=normalize_float(timeout))
        else:
            connector(host_value, normalize_int(port, default=21))
    login = getattr(ftp, "login", None)
    if callable(login):
        if username_value or password_value:
            login(user=username_value, passwd=password_value)
        else:
            login()
    if passive is not None:
        setter = getattr(ftp, "set_pasv", None)
        if callable(setter):
            setter(bool(passive))
    path = parsed.path.lstrip("/")
    if not path:
        raise ValueError("ftp uri must include a path")
    return ftp, path


def _quit_ftp_client(ftp: object) -> None:
    """Quit the FTP client when it supports quit."""
    quitter = getattr(ftp, "quit", None)
    if callable(quitter):
        quitter()


def _build_ftp_client(ftp_cls: object) -> object:
    """Return an FTP client instance from a class-like object or existing instance."""
    if not callable(ftp_cls):
        return ftp_cls
    factory = cast("Callable[[], object]", ftp_cls)
    return factory()
