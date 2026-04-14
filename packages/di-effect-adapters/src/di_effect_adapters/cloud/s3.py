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
from typing import cast

from di_effect_adapters.object_store import coerce_object_payload_bytes
from di_effect_adapters.object_store import parse_object_store_uri
from di_effect_adapters.object_store import read_object_payload_bytes
from di_effect_adapters.cloud.credentials import aws_credentials_from_mapping
from di_effect_adapters.cloud.credentials import create_boto3_client
from di_effect_adapters.cloud.credentials import load_aws_credentials

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'read_s3_object',
    'write_s3_object',
]

# ============================================================================
# Public API
# ============================================================================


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
    bucket, key = parse_object_store_uri(uri, scheme='s3')
    s3_client = cast(Any, _resolve_s3_client(params, client=client, boto3_module=boto3_module))
    response = s3_client.get_object(Bucket=bucket, Key=key)
    body = response.get('Body')
    return read_object_payload_bytes(body)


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
    bucket, key = parse_object_store_uri(uri, scheme='s3')
    payload = coerce_object_payload_bytes(data)
    s3_client = cast(Any, _resolve_s3_client(params, client=client, boto3_module=boto3_module))
    s3_client.put_object(Bucket=bucket, Key=key, Body=payload)
    return len(payload)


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
    credentials = aws_credentials_from_mapping(params) or load_aws_credentials()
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
