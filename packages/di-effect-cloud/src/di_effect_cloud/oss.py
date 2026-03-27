"""Aliyun OSS helpers for di-effect (optional oss2 integration).

Responsibility: Adapt aliyun OSS helpers for di-effect (optional oss2 integration).
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple
from urllib.parse import urlparse

import di_effect_core.config.env as env_module
from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable

# ============================================================================
# Dependency Guard
# ============================================================================

_OSS2 = optional('oss2')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OssCredentials',
    'create_oss_auth',
    'create_oss_bucket',
    'load_oss_credentials',
    'parse_oss_uri',
    'read_oss_object',
    'write_oss_object',
]

# ============================================================================
# Public API
# ============================================================================


def parse_oss_uri(uri: str) -> Tuple[str, str]:
    """Parse oss://bucket/key URIs.

    Args:
        uri (str): Input uri.

    Returns:
        Tuple[str, str]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    normalized = normalize_non_empty_str(uri, field='oss uri')
    parsed = urlparse(normalized)
    if parsed.scheme != 'oss':
        raise ValueError('oss uri must start with oss://')
    bucket = parsed.netloc
    key = parsed.path.lstrip('/')
    if not bucket or not key:
        raise ValueError('oss uri must include bucket and key')
    return bucket, key


@frozen
class OssCredentials:
    """Aliyun OSS credentials resolved from environment variables.

    Attributes:
        access_key_id (str): Stored access key id.
        access_key_secret (str): Stored access key secret.
        endpoint (str): Stored endpoint.
        security_token (Optional[str]): Stored security token.
    """

    access_key_id: str
    access_key_secret: str
    endpoint: str
    security_token: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        """Normalize credential fields after initialization."""
        access_key_id = normalize_non_empty_str(self.access_key_id, field='access_key_id')
        access_key_secret = normalize_non_empty_str(
            self.access_key_secret, field='access_key_secret'
        )
        endpoint = normalize_non_empty_str(self.endpoint, field='endpoint')
        object.__setattr__(self, 'access_key_id', access_key_id)
        object.__setattr__(self, 'access_key_secret', access_key_secret)
        object.__setattr__(self, 'endpoint', endpoint)
        if self.security_token is not None:
            token = normalize_non_empty_str(self.security_token, field='security_token')
            object.__setattr__(self, 'security_token', token)


def load_oss_credentials(environ: Optional[Mapping[str, str]] = None) -> Optional[OssCredentials]:
    """Load Aliyun OSS credentials from environment variables.

    Args:
        environ (Optional[Mapping[str, str]]): Input environ.

    Returns:
        Optional[OssCredentials]: Computed result.
    """
    access_key_id = env_module.get_env_raw('OSS_ACCESS_KEY_ID', environ=environ)
    access_key_secret = env_module.get_env_raw('OSS_ACCESS_KEY_SECRET', environ=environ)
    endpoint = env_module.get_env_raw('OSS_ENDPOINT', environ=environ)
    if not access_key_id or not access_key_secret or not endpoint:
        return None
    security_token = env_module.get_env_raw('OSS_SECURITY_TOKEN', environ=environ)
    return OssCredentials(
        access_key_id=access_key_id,
        access_key_secret=access_key_secret,
        endpoint=endpoint,
        security_token=security_token,
    )


def create_oss_auth(
    *,
    credentials: Optional[OssCredentials] = None,
    environ: Optional[Mapping[str, str]] = None,
    oss2_module: Optional[object] = None,
) -> object:
    """Create an oss2 Auth/StsAuth instance using env or explicit credentials.

    Args:
        credentials (Optional[OssCredentials]): Input credentials.
        environ (Optional[Mapping[str, str]]): Input environ.
        oss2_module (Optional[object]): Input oss2 module.

    Returns:
        object: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    creds = credentials or load_oss_credentials(environ=environ)
    if creds is None:
        raise ValueError('OSS credentials are required')
    module = oss2_module or _OSS2.require('oss2')
    if creds.security_token:
        auth_factory = getattr(module, 'StsAuth', None)
    else:
        auth_factory = getattr(module, 'Auth', None)
    auth_factory = require_callable(auth_factory, message='oss2 Auth factory not callable')
    if creds.security_token:
        return auth_factory(creds.access_key_id, creds.access_key_secret, creds.security_token)
    return auth_factory(creds.access_key_id, creds.access_key_secret)


def create_oss_bucket(
    bucket_name: str,
    *,
    endpoint: Optional[str] = None,
    credentials: Optional[OssCredentials] = None,
    environ: Optional[Mapping[str, str]] = None,
    oss2_module: Optional[object] = None,
) -> object:
    """Create an oss2 Bucket using env or explicit credentials.

    Args:
        bucket_name (str): Input bucket name.
        endpoint (Optional[str]): Input endpoint.
        credentials (Optional[OssCredentials]): Input credentials.
        environ (Optional[Mapping[str, str]]): Input environ.
        oss2_module (Optional[object]): Input oss2 module.

    Returns:
        object: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    bucket_name = normalize_non_empty_str(bucket_name, field='bucket_name')
    creds = credentials or load_oss_credentials(environ=environ)
    if creds is None:
        raise ValueError('OSS credentials are required')
    resolved_endpoint = normalize_non_empty_str(
        endpoint or creds.endpoint,
        field='endpoint',
    )
    module = oss2_module or _OSS2.require('oss2')
    bucket_factory = getattr(module, 'Bucket', None)
    bucket_factory = require_callable(bucket_factory, message='oss2 Bucket factory not callable')
    auth = create_oss_auth(credentials=creds, environ=environ, oss2_module=module)
    return bucket_factory(auth, resolved_endpoint, bucket_name)


def read_oss_object(
    uri: str,
    *,
    bucket: Optional[object] = None,
    credentials: Optional[OssCredentials] = None,
    environ: Optional[Mapping[str, str]] = None,
    oss2_module: Optional[object] = None,
) -> bytes:
    """Read an OSS object into bytes.

    Args:
        uri (str): Input uri.
        bucket (Optional[object]): Input bucket.
        credentials (Optional[OssCredentials]): Input credentials.
        environ (Optional[Mapping[str, str]]): Input environ.
        oss2_module (Optional[object]): Input oss2 module.

    Returns:
        bytes: Computed result.
    """
    bucket_name, key = parse_oss_uri(uri)
    active_bucket = bucket or create_oss_bucket(
        bucket_name,
        credentials=credentials,
        environ=environ,
        oss2_module=oss2_module,
    )
    getter = getattr(active_bucket, 'get_object', None)
    getter = require_callable(getter, message='oss bucket get_object not callable')
    obj = getter(key)
    reader = getattr(obj, 'read', None)
    payload = reader() if callable(reader) else obj
    return _coerce_bytes(payload)


def write_oss_object(
    uri: str,
    data: object,
    *,
    bucket: Optional[object] = None,
    credentials: Optional[OssCredentials] = None,
    environ: Optional[Mapping[str, str]] = None,
    oss2_module: Optional[object] = None,
) -> int:
    """Write bytes to an OSS object.

    Args:
        uri (str): Input uri.
        data (object): Input data.
        bucket (Optional[object]): Input bucket.
        credentials (Optional[OssCredentials]): Input credentials.
        environ (Optional[Mapping[str, str]]): Input environ.
        oss2_module (Optional[object]): Input oss2 module.

    Returns:
        int: Computed result.
    """
    bucket_name, key = parse_oss_uri(uri)
    payload = _coerce_bytes(data)
    active_bucket = bucket or create_oss_bucket(
        bucket_name,
        credentials=credentials,
        environ=environ,
        oss2_module=oss2_module,
    )
    putter = getattr(active_bucket, 'put_object', None)
    putter = require_callable(putter, message='oss bucket put_object not callable')
    putter(key, payload)
    return len(payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _coerce_bytes(value: object) -> bytes:
    """Coerce bytes.

    Args:
        value (object): Input value.

    Returns:
        bytes: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    if isinstance(value, bytes):
        return value
    if isinstance(value, bytearray):
        return bytes(value)
    if isinstance(value, memoryview):
        return value.tobytes()
    if isinstance(value, str):
        return value.encode('utf-8')
    raise TypeError('payload must be bytes or str')
