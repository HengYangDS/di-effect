"""SFTP client resolution helpers.

Responsibility: Resolve SFTP clients and normalized remote paths from connector URIs.
Usage: Import when SFTP-backed IO helpers need shared connection setup.
Boundary: Byte payload transfer lives in the sibling IO module.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple
from urllib.parse import urlparse

from di_effect_core.normalize.numbers import normalize_int
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.connectors.semantics import CONNECTOR_SFTP
from di_effect_data.runtime.integrations.dependencies import require_data_runtime_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_SFTP

# ============================================================================
# Public API
# ============================================================================


def resolve_sftp_client(
    uri: str,
    *,
    params: Mapping[str, object],
    client: Optional[object] = None,
    paramiko_module: Optional[object] = None,
) -> Tuple[object, str, Optional[object]]:
    """Resolve an SFTP client, normalized path, and optional transport owner."""
    parsed = urlparse(normalize_non_empty_str(uri, field='sftp uri'))
    if parsed.scheme != CONNECTOR_SFTP:
        raise ValueError('sftp uri must start with sftp://')
    path = parsed.path.lstrip('/')
    if not path:
        raise ValueError('sftp uri must include a path')
    if client is not None:
        return client, path, None

    host = parsed.hostname or params.get('host')
    if not host:
        raise ValueError('sftp host is required')
    port = normalize_int(parsed.port or params.get('port') or 22, default=22)
    username = parsed.username or params.get('username') or params.get('user')
    password = parsed.password or params.get('password')
    hostkey = params.get('hostkey')
    pkey = params.get('pkey') or params.get('private_key')

    paramiko = require_data_runtime_dependency(
        DEPENDENCY_SFTP,
        feature=CONNECTOR_SFTP,
        label='paramiko',
        module=paramiko_module,
    )
    transport_factory = getattr(paramiko, 'Transport', None)
    sftp_client = getattr(paramiko, 'SFTPClient', None)
    from_transport = getattr(sftp_client, 'from_transport', None) if sftp_client else None
    if not callable(transport_factory):
        raise TypeError('paramiko Transport factory not found')
    if not callable(from_transport):
        raise TypeError('paramiko SFTPClient.from_transport not found')
    transport = transport_factory((str(host), port))
    connector = getattr(transport, 'connect', None)
    if not callable(connector):
        raise TypeError('paramiko transport connect method not found')
    connector(
        **_build_connect_kwargs(
            username=username,
            password=password,
            hostkey=hostkey,
            pkey=pkey,
        )
    )
    return from_transport(transport), path, transport


# ============================================================================
# Private Helpers
# ============================================================================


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
        kwargs['username'] = str(username)
    if password:
        kwargs['password'] = str(password)
    if hostkey is not None:
        kwargs['hostkey'] = hostkey
    if pkey is not None:
        kwargs['pkey'] = pkey
    return kwargs
