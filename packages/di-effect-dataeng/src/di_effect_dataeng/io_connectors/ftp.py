"""FTP connector helpers.

Responsibility: Adapt FTP connector helpers.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from io import BytesIO
from typing import Mapping
from typing import Optional
from typing import Tuple
from urllib.parse import urlparse

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable
from di_effect_dataeng.io_connectors.base import _coerce_bytes

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'read_ftp_object',
]

# ============================================================================
# Public API
# ============================================================================


def read_ftp_object(
    uri: str,
    *,
    params: Optional[Mapping[str, object]] = None,
    ftp_class: Optional[object] = None,
) -> bytes:
    """Read bytes from an FTP path.

    Args:
        uri (str): Input uri.
        params (Optional[Mapping[str, object]]): Input params.
        ftp_class (Optional[object]): Input ftp class.

    Returns:
        bytes: Computed result.
    """
    active_params = dict(params or {})
    ftp, path = _resolve_ftp_client(uri, params=active_params, ftp_class=ftp_class)
    chunks = []

    def _collector(chunk: bytes) -> None:
        chunks.append(chunk)

    retr = getattr(ftp, 'retrbinary', None)
    retr = require_callable(retr, message='ftp retrbinary not found')
    retr('RETR ' + path, _collector)
    quitter = getattr(ftp, 'quit', None)
    if callable(quitter):
        quitter()
    return b''.join(chunks)


# ============================================================================
# Private Helpers
# ============================================================================


def _write_ftp_object(
    uri: str,
    data: object,
    *,
    params: Mapping[str, object],
    ftp_class: Optional[object],
) -> int:
    """Write ftp object.

    Args:
        uri (str): Input uri.
        data (object): Input data.
        params (Mapping[str, object]): Input params.
        ftp_class (Optional[object]): Input ftp class.

    Returns:
        int: Computed result.
    """
    ftp, path = _resolve_ftp_client(uri, params=params, ftp_class=ftp_class)
    payload = _coerce_bytes(data)
    stor = getattr(ftp, 'storbinary', None)
    stor = require_callable(stor, message='ftp storbinary not found')
    stor('STOR ' + path, BytesIO(payload))
    quitter = getattr(ftp, 'quit', None)
    if callable(quitter):
        quitter()
    return len(payload)


def _resolve_ftp_client(  # noqa: C901
    uri: str,
    *,
    params: Mapping[str, object],
    ftp_class: Optional[object],
) -> Tuple[object, str]:
    """Resolve ftp client.

    Args:
        uri (str): Input uri.
        params (Mapping[str, object]): Input params.
        ftp_class (Optional[object]): Input ftp class.

    Returns:
        Tuple[object, str]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    parsed = urlparse(normalize_non_empty_str(uri, field='ftp uri'))
    if parsed.scheme != 'ftp':
        raise ValueError('ftp uri must start with ftp://')
    host = parsed.hostname or params.get('host')
    if not host:
        raise ValueError('ftp host is required')
    host_value = str(host)
    port = parsed.port or params.get('port') or 21
    username = parsed.username or params.get('username') or params.get('user')
    password = parsed.password or params.get('password')
    username_value = str(username) if username else None
    password_value = str(password) if password else None
    timeout = params.get('timeout_s')
    passive = params.get('passive')
    ftp_cls = ftp_class
    if ftp_cls is None:
        import ftplib  # nosec B402
        # FTP support is retained for interoperability; prefer SFTP in new code.

        ftp_cls = ftplib.FTP  # noqa: S321
    ftp = ftp_cls() if callable(ftp_cls) else ftp_cls
    connector = getattr(ftp, 'connect', None)
    if callable(connector):
        if timeout is not None:
            connector(host_value, _coerce_int(port, default=21), timeout=_coerce_float(timeout))
        else:
            connector(host_value, _coerce_int(port, default=21))
    login = getattr(ftp, 'login', None)
    if callable(login):
        if username_value or password_value:
            login(user=username_value, passwd=password_value)
        else:
            login()
    if passive is not None:
        setter = getattr(ftp, 'set_pasv', None)
        if callable(setter):
            setter(bool(passive))
    path = parsed.path.lstrip('/')
    if not path:
        raise ValueError('ftp uri must include a path')
    return ftp, path


def _coerce_int(value: object, default: int) -> int:
    """Coerce int.

    Args:
        value (object): Input value.
        default (int): Input default.

    Returns:
        int: Computed result.
    """
    if value is None:
        return default
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return default
    return default


def _coerce_float(value: object) -> float:
    """Coerce float.

    Args:
        value (object): Input value.

    Returns:
        float: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    if value is None:
        raise ValueError('timeout_s must be provided')
    if isinstance(value, bool):
        return float(int(value))
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        return float(value)
    return float(str(value))
