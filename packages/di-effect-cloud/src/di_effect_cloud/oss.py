"""Aliyun OSS helpers for di-effect (optional oss2 integration)."""

from typing import Mapping
from typing import Optional

from di_effect_compat.patches import frozen
import di_effect_core.env as env_module
from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.optional import optional

__all__ = [
    'OssCredentials',
    'create_oss_auth',
    'create_oss_bucket',
    'load_oss_credentials',
]

OSS2 = optional('oss2')


@frozen
class OssCredentials:
    """Aliyun OSS credentials resolved from environment variables."""

    access_key_id: str
    access_key_secret: str
    endpoint: str
    security_token: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        access_key_id = normalize_non_empty_str(self.access_key_id, field='access_key_id')
        access_key_secret = normalize_non_empty_str(self.access_key_secret, field='access_key_secret')
        endpoint = normalize_non_empty_str(self.endpoint, field='endpoint')
        object.__setattr__(self, 'access_key_id', access_key_id)
        object.__setattr__(self, 'access_key_secret', access_key_secret)
        object.__setattr__(self, 'endpoint', endpoint)
        if self.security_token is not None:
            token = normalize_non_empty_str(self.security_token, field='security_token')
            object.__setattr__(self, 'security_token', token)


def load_oss_credentials(environ: Optional[Mapping[str, str]] = None) -> Optional[OssCredentials]:
    """Load Aliyun OSS credentials from environment variables."""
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
    """Create an oss2 Auth/StsAuth instance using env or explicit credentials."""
    creds = credentials or load_oss_credentials(environ=environ)
    if creds is None:
        raise ValueError('OSS credentials are required')
    module = oss2_module or OSS2.require('oss2')
    if creds.security_token:
        auth_factory = getattr(module, 'StsAuth', None)
    else:
        auth_factory = getattr(module, 'Auth', None)
    if not callable(auth_factory):
        raise AttributeError('oss2 Auth factory not found')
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
    """Create an oss2 Bucket using env or explicit credentials."""
    bucket_name = normalize_non_empty_str(bucket_name, field='bucket_name')
    creds = credentials or load_oss_credentials(environ=environ)
    if creds is None:
        raise ValueError('OSS credentials are required')
    resolved_endpoint = normalize_non_empty_str(
        endpoint or creds.endpoint,
        field='endpoint',
    )
    module = oss2_module or OSS2.require('oss2')
    bucket_factory = getattr(module, 'Bucket', None)
    if not callable(bucket_factory):
        raise AttributeError('oss2 Bucket factory not found')
    auth = create_oss_auth(credentials=creds, environ=environ, oss2_module=module)
    return bucket_factory(auth, resolved_endpoint, bucket_name)
