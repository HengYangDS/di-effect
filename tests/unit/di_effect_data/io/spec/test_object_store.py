"""Tests for object-store IO specs."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.spec.object_store import ftp_sink
from di_effect_data.io.spec.object_store import ftp_source
from di_effect_data.io.spec.object_store import oss_source
from di_effect_data.io.spec.object_store import s3_sink
from di_effect_data.io.spec.object_store import s3_source
from di_effect_data.io.spec.object_store import sftp_sink
from di_effect_data.io.spec.object_store import sftp_source

# ============================================================================
# Tests
# ============================================================================


def test_s3_source_normalizes_format() -> None:
    metadata = s3_source('s3://warehouse/orders.parquet', fmt='PARQUET')
    assert metadata == {
        'source.type': 's3',
        'source.uri': 's3://warehouse/orders.parquet',
        'source.format': 'parquet',
    }


def test_object_spec_helpers_cover_variants() -> None:
    metadata = s3_sink('s3://warehouse/orders.json', fmt='JSON', params={'acl': 'private'})
    assert metadata['sink.type'] == 's3'
    assert metadata['sink.format'] == 'json'
    assert metadata['sink.params']['acl'] == 'private'

    metadata = oss_source('oss://warehouse/orders.csv', fmt='CSV', params={'encoding': 'utf-8'})
    assert metadata['source.type'] == 'oss'
    assert metadata['source.format'] == 'csv'
    assert metadata['source.params']['encoding'] == 'utf-8'

    metadata = ftp_source('ftp://warehouse/orders.csv', fmt='CSV')
    assert metadata['source.type'] == 'ftp'
    assert metadata['source.format'] == 'csv'

    metadata = ftp_sink('ftp://warehouse/orders.json', fmt='JSON')
    assert metadata['sink.type'] == 'ftp'
    assert metadata['sink.format'] == 'json'

    metadata = sftp_source('sftp://warehouse/orders.csv', fmt='CSV')
    assert metadata['source.type'] == 'sftp'
    assert metadata['source.format'] == 'csv'

    metadata = sftp_sink('sftp://warehouse/orders.json', fmt='JSON')
    assert metadata['sink.type'] == 'sftp'
    assert metadata['sink.format'] == 'json'
