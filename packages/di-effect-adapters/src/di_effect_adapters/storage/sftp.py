"""SFTP object helpers for di-effect (optional paramiko integration).

Responsibility: Open an SFTP session and read or write one object by URI.
Usage: Import to read or write bytes at an SFTP path; pass `client` or `paramiko_module` to supply
the client.
Boundary: No payload decoding; the client and the transport are closed after each call.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from io import BytesIO
from urllib.parse import urlparse

from di_effect_adapters.integrations.dependencies import require_adapter_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_SFTP
from di_effect_adapters.storage.object_store import coerce_object_payload_bytes
from di_effect_core.normalize.numbers import normalize_int
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable

# ============================================================================
# Public API
# ============================================================================


def read_sftp_object(
    uri: str,
    *,
    params: Mapping[str, object] | None = None,
    client: object | None = None,
    paramiko_module: object | None = None,
) -> bytes:
    """Read bytes from an SFTP path."""
    sftp, path, transport = _resolve_sftp_client(
        uri,
        params=dict(params or {}),
        client=client,
        paramiko_module=paramiko_module,
    )
    try:
        opener = getattr(sftp, "open", None)
        if callable(opener):
            with opener(path, "rb") as handle:
                return handle.read()
        buffer = BytesIO()
        getfo = getattr(sftp, "getfo", None)
        getfo = require_callable(getfo, message="sftp getfo not found")
        getfo(path, buffer)
        return buffer.getvalue()
    finally:
        _close_sftp_resources(sftp, transport)


def write_sftp_object(
    uri: str,
    data: object,
    *,
    params: Mapping[str, object] | None = None,
    client: object | None = None,
    paramiko_module: object | None = None,
) -> int:
    """Write bytes to an SFTP path."""
    sftp, path, transport = _resolve_sftp_client(
        uri,
        params=dict(params or {}),
        client=client,
        paramiko_module=paramiko_module,
    )
    payload = coerce_object_payload_bytes(data)
    try:
        opener = getattr(sftp, "open", None)
        if callable(opener):
            with opener(path, "wb") as handle:
                handle.write(payload)
        else:
            putfo = getattr(sftp, "putfo", None)
            putfo = require_callable(putfo, message="sftp putfo not found")
            putfo(BytesIO(payload), path)
    finally:
        _close_sftp_resources(sftp, transport)
    return len(payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_sftp_client(
    uri: str,
    *,
    params: Mapping[str, object],
    client: object | None = None,
    paramiko_module: object | None = None,
) -> tuple[object, str, object | None]:
    """Resolve an SFTP client, normalized path, and optional transport owner."""
    parsed = urlparse(normalize_non_empty_str(uri, field="sftp uri"))
    if parsed.scheme != "sftp":
        raise ValueError("sftp uri must start with sftp://")
    path = parsed.path.lstrip("/")
    if not path:
        raise ValueError("sftp uri must include a path")
    if client is not None:
        return client, path, None

    host = parsed.hostname or params.get("host")
    if not host:
        raise ValueError("sftp host is required")
    port = normalize_int(parsed.port or params.get("port") or 22, default=22)
    username = parsed.username or params.get("username") or params.get("user")
    password = parsed.password or params.get("password")
    hostkey = params.get("hostkey")
    pkey = params.get("pkey") or params.get("private_key")

    paramiko = require_adapter_dependency(
        DEPENDENCY_SFTP,
        feature="sftp",
        label="paramiko",
        module=paramiko_module,
    )
    transport_factory = getattr(paramiko, "Transport", None)
    sftp_client = getattr(paramiko, "SFTPClient", None)
    from_transport = getattr(sftp_client, "from_transport", None) if sftp_client else None
    if not callable(transport_factory):
        raise TypeError("paramiko Transport factory not found")
    if not callable(from_transport):
        raise TypeError("paramiko SFTPClient.from_transport not found")
    transport = transport_factory((str(host), port))
    try:
        connector = getattr(transport, "connect", None)
        if not callable(connector):
            raise TypeError("paramiko transport connect method not found")
        connector(
            **_build_connect_kwargs(
                username=username,
                password=password,
                hostkey=hostkey,
                pkey=pkey,
            )
        )
        return from_transport(transport), path, transport
    except BaseException:
        transport_closer = getattr(transport, "close", None)
        if callable(transport_closer):
            transport_closer()
        raise


def _build_connect_kwargs(
    *,
    username: object,
    password: object,
    hostkey: object,
    pkey: object,
) -> Mapping[str, object]:
    """Build explicit Paramiko transport connection kwargs."""
    kwargs = {}
    if username:
        kwargs["username"] = str(username)
    if password:
        kwargs["password"] = str(password)
    if hostkey is not None:
        kwargs["hostkey"] = hostkey
    if pkey is not None:
        kwargs["pkey"] = pkey
    return kwargs


def _close_sftp_resources(sftp: object, transport: object | None) -> None:
    """Close SFTP client and owned transport when available."""
    closer = getattr(sftp, "close", None)
    if callable(closer):
        closer()
    if transport is not None:
        transport_closer = getattr(transport, "close", None)
        if callable(transport_closer):
            transport_closer()
