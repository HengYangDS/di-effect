"""FTP client resolution helpers.

Responsibility: Resolve configured FTP client instances and normalized remote paths.
Usage: Import when FTP-backed IO helpers need shared connection setup.
Boundary: Byte payload transfer lives in the sibling IO module.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast
from urllib.parse import urlparse

from di_effect_core.normalize.numbers import normalize_float
from di_effect_core.normalize.numbers import normalize_int
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.connectors.semantics import CONNECTOR_FTP

# ============================================================================
# Public API
# ============================================================================


def resolve_ftp_client(  # noqa: C901
    uri: str,
    *,
    params: Mapping[str, object],
    ftp_class: Optional[object],
) -> Tuple[object, str]:
    """Resolve an FTP client and normalized path."""
    parsed = urlparse(normalize_non_empty_str(uri, field='ftp uri'))
    if parsed.scheme != CONNECTOR_FTP:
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
    ftp_cls: object = ftp_class
    if ftp_cls is None:
        import ftplib  # nosec B402

        # FTP support is retained for interoperability; prefer SFTP in new code.

        ftp_cls = ftplib.FTP  # noqa: S321
    ftp = _build_ftp_client(ftp_cls)
    connector = getattr(ftp, 'connect', None)
    if callable(connector):
        if timeout is not None:
            connector(host_value, normalize_int(port, default=21), timeout=normalize_float(timeout))
        else:
            connector(host_value, normalize_int(port, default=21))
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


# ============================================================================
# Private Helpers
# ============================================================================


def _build_ftp_client(ftp_cls: object) -> object:
    """Return an FTP client instance from a class-like object or existing instance."""
    if not callable(ftp_cls):
        return ftp_cls
    factory = cast(Callable[[], object], ftp_cls)
    return factory()
