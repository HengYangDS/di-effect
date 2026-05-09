"""Object-store connector-registration helpers.

Responsibility: Register object-store IO handlers on an IOManager.
Usage: Import when wiring S3, OSS, FTP, or SFTP object-storage support.
Boundary: No database, local-file, HTTP API, or Redis registration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_data.io.connectors.registration.storage.object_store.sink import (
    build_object_store_sink_handler,
)
from di_effect_data.io.connectors.registration.storage.object_store.source import (
    build_object_store_source_handler,
)
from di_effect_data.io.connectors.semantics import object_store_connector_kinds
from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Public API
# ============================================================================


def register_object_store_io(
    io_manager: IOManager,
    *,
    s3_client: Optional[object] = None,
    oss_bucket: Optional[object] = None,
    ftp_class: Optional[object] = None,
    sftp_client: Optional[object] = None,
    boto3_module: Optional[object] = None,
    oss2_module: Optional[object] = None,
    paramiko_module: Optional[object] = None,
) -> None:
    """Register object store IO handlers on an IOManager."""
    source_handler = build_object_store_source_handler(
        s3_client=s3_client,
        oss_bucket=oss_bucket,
        ftp_class=ftp_class,
        sftp_client=sftp_client,
        boto3_module=boto3_module,
        oss2_module=oss2_module,
        paramiko_module=paramiko_module,
    )
    sink_handler = build_object_store_sink_handler(
        s3_client=s3_client,
        oss_bucket=oss_bucket,
        ftp_class=ftp_class,
        sftp_client=sftp_client,
        boto3_module=boto3_module,
        oss2_module=oss2_module,
        paramiko_module=paramiko_module,
    )
    for connector_type in object_store_connector_kinds():
        io_manager.register_source(connector_type, source_handler)
        io_manager.register_sink(connector_type, sink_handler)
