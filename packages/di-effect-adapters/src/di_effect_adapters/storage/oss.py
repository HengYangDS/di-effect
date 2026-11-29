"""Aliyun OSS helpers for di-effect (optional oss2 integration).

Responsibility: Adapt aliyun OSS helpers for di-effect (optional oss2 integration).
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from attrs import frozen

import di_effect_stdlib.config.environ as env_module
from di_effect_adapters.integrations.dependencies import adapter_optional_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_OSS
from di_effect_adapters.storage.object_store import coerce_object_payload_bytes
from di_effect_adapters.storage.object_store import parse_object_store_uri
from di_effect_adapters.storage.object_store import read_object_payload_bytes
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable

# ============================================================================
# Types and Constants
# ============================================================================

_OSS2 = adapter_optional_dependency(DEPENDENCY_OSS)

# ============================================================================
# Public API
# ============================================================================


@frozen
class OssCredentials:
    """Aliyun OSS credentials resolved from environment variables."""

    access_key_id: str
    access_key_secret: str
    endpoint: str
    security_token: str | None = None

    def __attrs_post_init__(self) -> None:
        """Normalize credential fields after initialization."""
        access_key_id = normalize_non_empty_str(self.access_key_id, field="access_key_id")
        access_key_secret = normalize_non_empty_str(
            self.access_key_secret, field="access_key_secret"
        )
        endpoint = normalize_non_empty_str(self.endpoint, field="endpoint")
        object.__setattr__(self, "access_key_id", access_key_id)
        object.__setattr__(self, "access_key_secret", access_key_secret)
        object.__setattr__(self, "endpoint", endpoint)
        if self.security_token is not None:
            token = normalize_non_empty_str(self.security_token, field="security_token")
            object.__setattr__(self, "security_token", token)


def load_oss_credentials(environ: Mapping[str, str] | None = None) -> OssCredentials | None:
    """Load Aliyun OSS credentials from environment variables."""
    access_key_id = env_module.get_env_raw("OSS_ACCESS_KEY_ID", environ=environ)
    access_key_secret = env_module.get_env_raw("OSS_ACCESS_KEY_SECRET", environ=environ)
    endpoint = env_module.get_env_raw("OSS_ENDPOINT", environ=environ)
    if not access_key_id or not access_key_secret or not endpoint:
        return None
    security_token = env_module.get_env_raw("OSS_SECURITY_TOKEN", environ=environ)
    return OssCredentials(
        access_key_id=access_key_id,
        access_key_secret=access_key_secret,
        endpoint=endpoint,
        security_token=security_token,
    )


def create_oss_auth(
    *,
    credentials: OssCredentials | None = None,
    environ: Mapping[str, str] | None = None,
    oss2_module: object | None = None,
) -> object:
    """Create an oss2 Auth/StsAuth instance using env or explicit credentials."""
    creds = credentials or load_oss_credentials(environ=environ)
    if creds is None:
        raise ValueError("OSS credentials are required")
    module = oss2_module if oss2_module is not None else _OSS2.require("oss2")
    if creds.security_token:
        auth_factory = getattr(module, "StsAuth", None)
    else:
        auth_factory = getattr(module, "Auth", None)
    auth_factory = require_callable(auth_factory, message="oss2 Auth factory not callable")
    if creds.security_token:
        return auth_factory(creds.access_key_id, creds.access_key_secret, creds.security_token)
    return auth_factory(creds.access_key_id, creds.access_key_secret)


def create_oss_bucket(
    bucket_name: str,
    *,
    endpoint: str | None = None,
    credentials: OssCredentials | None = None,
    environ: Mapping[str, str] | None = None,
    oss2_module: object | None = None,
) -> object:
    """Create an oss2 Bucket using env or explicit credentials."""
    bucket_name = normalize_non_empty_str(bucket_name, field="bucket_name")
    creds = credentials or load_oss_credentials(environ=environ)
    if creds is None:
        raise ValueError("OSS credentials are required")
    resolved_endpoint = normalize_non_empty_str(
        endpoint or creds.endpoint,
        field="endpoint",
    )
    module = oss2_module if oss2_module is not None else _OSS2.require("oss2")
    bucket_factory = getattr(module, "Bucket", None)
    bucket_factory = require_callable(bucket_factory, message="oss2 Bucket factory not callable")
    auth = create_oss_auth(credentials=creds, environ=environ, oss2_module=module)
    return bucket_factory(auth, resolved_endpoint, bucket_name)


def read_oss_object(
    uri: str,
    *,
    bucket: object | None = None,
    credentials: OssCredentials | None = None,
    environ: Mapping[str, str] | None = None,
    oss2_module: object | None = None,
) -> bytes:
    """Read an OSS object into bytes."""
    bucket_name, key = parse_object_store_uri(uri, scheme="oss")
    active_bucket = (
        bucket
        if bucket is not None
        else create_oss_bucket(
            bucket_name,
            credentials=credentials,
            environ=environ,
            oss2_module=oss2_module,
        )
    )
    getter = getattr(active_bucket, "get_object", None)
    getter = require_callable(getter, message="oss bucket get_object not callable")
    obj = getter(key)
    return read_object_payload_bytes(obj)


def write_oss_object(
    uri: str,
    data: object,
    *,
    bucket: object | None = None,
    credentials: OssCredentials | None = None,
    environ: Mapping[str, str] | None = None,
    oss2_module: object | None = None,
) -> int:
    """Write bytes to an OSS object."""
    bucket_name, key = parse_object_store_uri(uri, scheme="oss")
    payload = coerce_object_payload_bytes(data)
    active_bucket = (
        bucket
        if bucket is not None
        else create_oss_bucket(
            bucket_name,
            credentials=credentials,
            environ=environ,
            oss2_module=oss2_module,
        )
    )
    putter = getattr(active_bucket, "put_object", None)
    putter = require_callable(putter, message="oss bucket put_object not callable")
    putter(key, payload)
    return len(payload)
