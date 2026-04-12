"""Cloud credential resolution.

Responsibility: Resolve cloud credentials from environment and optional profiles.
Usage: Use to build provider sessions from env configuration.
Boundary: Does not manage credential storage or rotation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional

import di_effect_core.config.env as env_module
from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable

# ============================================================================
# Dependency Guard
# ============================================================================

_BOTO3 = optional('boto3')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AwsCredentials',
    'aws_credentials_from_mapping',
    'create_boto3_client',
    'create_boto3_resource',
    'create_boto3_session',
    'load_aws_credentials',
    'resolve_aws_region',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class AwsCredentials:
    """AWS credentials resolved from environment variables.

    Attributes:
        access_key_id (str): Stored access key id.
        secret_access_key (str): Stored secret access key.
        session_token (Optional[str]): Stored session token.
        region (Optional[str]): Stored region.
    """

    access_key_id: str
    secret_access_key: str
    session_token: Optional[str] = None
    region: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        """Normalize credential fields after initialization."""
        access_key_id = normalize_non_empty_str(self.access_key_id, field='access_key_id')
        secret_access_key = normalize_non_empty_str(
            self.secret_access_key, field='secret_access_key'
        )
        object.__setattr__(self, 'access_key_id', access_key_id)
        object.__setattr__(self, 'secret_access_key', secret_access_key)
        if self.session_token is not None:
            session_token = normalize_non_empty_str(self.session_token, field='session_token')
            object.__setattr__(self, 'session_token', session_token)
        if self.region is not None:
            region = normalize_non_empty_str(self.region, field='region')
            object.__setattr__(self, 'region', region)


def resolve_aws_region(environ: Optional[Mapping[str, str]] = None) -> Optional[str]:
    """Resolve AWS region from environment variables.

    Args:
        environ (Optional[Mapping[str, str]]): Input environ.

    Returns:
        Optional[str]: Computed result.
    """
    region = env_module.get_env_raw('AWS_REGION', environ=environ)
    if not region:
        region = env_module.get_env_raw('AWS_DEFAULT_REGION', environ=environ)
    if not region:
        return None
    return normalize_non_empty_str(region, field='region')


def load_aws_credentials(environ: Optional[Mapping[str, str]] = None) -> Optional[AwsCredentials]:
    """Load AWS credentials from environment variables.

    Args:
        environ (Optional[Mapping[str, str]]): Input environ.

    Returns:
        Optional[AwsCredentials]: Computed result.
    """
    access_key_id = env_module.get_env_raw('AWS_ACCESS_KEY_ID', environ=environ)
    secret_access_key = env_module.get_env_raw('AWS_SECRET_ACCESS_KEY', environ=environ)
    if not access_key_id or not secret_access_key:
        return None
    session_token = env_module.get_env_raw('AWS_SESSION_TOKEN', environ=environ)
    region = resolve_aws_region(environ=environ)
    return AwsCredentials(
        access_key_id=access_key_id,
        secret_access_key=secret_access_key,
        session_token=session_token,
        region=region,
    )


def aws_credentials_from_mapping(
    params: Optional[Mapping[str, object]],
) -> Optional[AwsCredentials]:
    """Build AWS credentials from one generic parameter mapping.

    Args:
        params (Optional[Mapping[str, object]]): Input parameter mapping.

    Returns:
        Optional[AwsCredentials]: Parsed credentials when present.
    """
    if not params:
        return None
    access_key = params.get('aws_access_key_id')
    secret_key = params.get('aws_secret_access_key')
    if not access_key or not secret_key:
        return None
    return AwsCredentials(
        access_key_id=str(access_key),
        secret_access_key=str(secret_key),
        session_token=(
            str(params['aws_session_token']) if params.get('aws_session_token') else None
        ),
        region=(str(params['aws_region']) if params.get('aws_region') else None),
    )


def create_boto3_session(
    *,
    environ: Optional[Mapping[str, str]] = None,
    credentials: Optional[AwsCredentials] = None,
    region: Optional[str] = None,
    profile: Optional[str] = None,
    boto3_module: Optional[object] = None,
) -> Any:
    """Create a boto3 Session using env or explicit credentials.

    Args:
        environ (Optional[Mapping[str, str]]): Input environ.
        credentials (Optional[AwsCredentials]): Input credentials.
        region (Optional[str]): Input region.
        profile (Optional[str]): Input profile.
        boto3_module (Optional[object]): Input boto3 module.

    Returns:
        Any: Computed result.
    """
    creds = credentials or load_aws_credentials(environ=environ)
    resolved_region = region or resolve_aws_region(environ=environ)
    module = boto3_module or _BOTO3.require('boto3_session')
    session_factory = _resolve_boto3_session_factory(module)
    kwargs = {}
    if profile:
        kwargs['profile_name'] = profile
    if resolved_region:
        kwargs['region_name'] = resolved_region
    if creds is not None:
        kwargs['aws_access_key_id'] = creds.access_key_id
        kwargs['aws_secret_access_key'] = creds.secret_access_key
        if creds.session_token:
            kwargs['aws_session_token'] = creds.session_token
    return session_factory(**kwargs)


def create_boto3_client(
    service_name: str,
    *,
    session: Optional[object] = None,
    environ: Optional[Mapping[str, str]] = None,
    credentials: Optional[AwsCredentials] = None,
    region: Optional[str] = None,
    profile: Optional[str] = None,
    boto3_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a boto3 client for a given service.

    Args:
        service_name (str): Input service name.
        session (Optional[object]): Input session.
        environ (Optional[Mapping[str, str]]): Input environ.
        credentials (Optional[AwsCredentials]): Input credentials.
        region (Optional[str]): Input region.
        profile (Optional[str]): Input profile.
        boto3_module (Optional[object]): Input boto3 module.
        **kwargs (Any): Keyword arguments.

    Returns:
        Any: Computed result.
    """
    active_session = session or create_boto3_session(
        environ=environ,
        credentials=credentials,
        region=region,
        profile=profile,
        boto3_module=boto3_module,
    )
    client_factory = getattr(active_session, 'client', None)
    client_factory = require_callable(
        client_factory, message='boto3 Session client factory not callable'
    )
    return client_factory(service_name, **kwargs)


def create_boto3_resource(
    service_name: str,
    *,
    session: Optional[object] = None,
    environ: Optional[Mapping[str, str]] = None,
    credentials: Optional[AwsCredentials] = None,
    region: Optional[str] = None,
    profile: Optional[str] = None,
    boto3_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a boto3 resource for a given service.

    Args:
        service_name (str): Input service name.
        session (Optional[object]): Input session.
        environ (Optional[Mapping[str, str]]): Input environ.
        credentials (Optional[AwsCredentials]): Input credentials.
        region (Optional[str]): Input region.
        profile (Optional[str]): Input profile.
        boto3_module (Optional[object]): Input boto3 module.
        **kwargs (Any): Keyword arguments.

    Returns:
        Any: Computed result.
    """
    active_session = session or create_boto3_session(
        environ=environ,
        credentials=credentials,
        region=region,
        profile=profile,
        boto3_module=boto3_module,
    )
    resource_factory = getattr(active_session, 'resource', None)
    resource_factory = require_callable(
        resource_factory, message='boto3 Session resource factory not callable'
    )
    return resource_factory(service_name, **kwargs)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_boto3_session_factory(module: object) -> Any:
    """Resolve boto3 session factory.

    Args:
        module (object): Input module.

    Returns:
        Any: Computed result.

    Raises:
        AttributeError: Raised when the operation fails.
    """
    session_factory = getattr(module, 'Session', None)
    if callable(session_factory):
        return session_factory
    session_module = getattr(module, 'session', None)
    if session_module is not None:
        session_factory = getattr(session_module, 'Session', None)
        if callable(session_factory):
            return session_factory
    raise AttributeError('boto3 Session factory not found')
