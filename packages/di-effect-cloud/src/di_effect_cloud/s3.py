"""S3 object helpers for di-effect (optional boto3 integration).

Responsibility: Adapt S3 object helpers for di-effect (optional boto3 integration).
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast
from urllib.parse import urlparse

from di_effect_cloud.credentials import AwsCredentials
from di_effect_cloud.credentials import create_boto3_client
from di_effect_cloud.credentials import load_aws_credentials
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'parse_s3_uri',
    'read_s3_object',
    'write_s3_object',
]

# ============================================================================
# Public API
# ============================================================================


def parse_s3_uri(uri: str) -> Tuple[str, str]:
    """Parse s3://bucket/key URIs.

    Args:
        uri (str): Input uri.

    Returns:
        Tuple[str, str]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    normalized = normalize_non_empty_str(uri, field='s3 uri')
    parsed = urlparse(normalized)
    if parsed.scheme != 's3':
        raise ValueError('s3 uri must start with s3://')
    bucket = parsed.netloc
    key = parsed.path.lstrip('/')
    if not bucket or not key:
        raise ValueError('s3 uri must include bucket and key')
    return bucket, key


def read_s3_object(
    uri: str,
    *,
    client: Optional[object] = None,
    params: Optional[Mapping[str, object]] = None,
    boto3_module: Optional[object] = None,
) -> bytes:
    """Read an S3 object into bytes.

    Args:
        uri (str): Input uri.
        client (Optional[object]): Input client.
        params (Optional[Mapping[str, object]]): Input params.
        boto3_module (Optional[object]): Input boto3 module.

    Returns:
        bytes: Computed result.
    """
    bucket, key = parse_s3_uri(uri)
    s3_client = cast(Any, _resolve_s3_client(params, client=client, boto3_module=boto3_module))
    response = s3_client.get_object(Bucket=bucket, Key=key)
    body = response.get('Body')
    payload = body.read() if hasattr(body, 'read') else body
    return _coerce_bytes(payload)


def write_s3_object(
    uri: str,
    data: object,
    *,
    client: Optional[object] = None,
    params: Optional[Mapping[str, object]] = None,
    boto3_module: Optional[object] = None,
) -> int:
    """Write bytes to an S3 object.

    Args:
        uri (str): Input uri.
        data (object): Input data.
        client (Optional[object]): Input client.
        params (Optional[Mapping[str, object]]): Input params.
        boto3_module (Optional[object]): Input boto3 module.

    Returns:
        int: Computed result.
    """
    bucket, key = parse_s3_uri(uri)
    payload = _coerce_bytes(data)
    s3_client = cast(Any, _resolve_s3_client(params, client=client, boto3_module=boto3_module))
    s3_client.put_object(Bucket=bucket, Key=key, Body=payload)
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


def _credentials_from_params(params: Optional[Mapping[str, object]]) -> Optional[AwsCredentials]:
    """Return credentials from params.

    Args:
        params (Optional[Mapping[str, object]]): Input params.

    Returns:
        Optional[AwsCredentials]: Computed result.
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


def _resolve_s3_client(
    params: Optional[Mapping[str, object]],
    *,
    client: Optional[object] = None,
    boto3_module: Optional[object] = None,
) -> object:
    """Resolve s3 client.

    Args:
        params (Optional[Mapping[str, object]]): Input params.
        client (Optional[object]): Input client.
        boto3_module (Optional[object]): Input boto3 module.

    Returns:
        object: Computed result.
    """
    if client is not None:
        return client
    profile = params.get('aws_profile') if params else None
    region = params.get('aws_region') if params else None
    endpoint_url = params.get('endpoint_url') if params else None
    profile_value = str(profile) if profile else None
    region_value = str(region) if region else None
    credentials = _credentials_from_params(params) or load_aws_credentials()
    if endpoint_url:
        return create_boto3_client(
            's3',
            credentials=credentials,
            region=region_value,
            profile=profile_value,
            boto3_module=boto3_module,
            endpoint_url=str(endpoint_url),
        )
    return create_boto3_client(
        's3',
        credentials=credentials,
        region=region_value,
        profile=profile_value,
        boto3_module=boto3_module,
    )
