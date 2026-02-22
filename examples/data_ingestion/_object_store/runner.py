"""Runner for the object store example."""

# ============================================================================
# Imports
# ============================================================================

import tempfile
from pathlib import Path
from typing import Dict

from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.pipeline.plan import export_mermaid

from examples.data_ingestion._object_store.constants import FTP_OBJECT_KEY
from examples.data_ingestion._object_store.constants import OSS_OBJECT_KEY
from examples.data_ingestion._object_store.constants import PIPELINE_NAME
from examples.data_ingestion._object_store.constants import S3_BUCKET
from examples.data_ingestion._object_store.constants import S3_KEY
from examples.data_ingestion._object_store.io import _build_io_manager
from examples.data_ingestion._object_store.pipeline import build_object_store_poc

# ============================================================================
# Public API
# ============================================================================


def build_object_store_payload() -> Dict[str, object]:
    """Build the object-store ingestion payload with stubbed IO clients."""
    with tempfile.TemporaryDirectory() as tmpdir:
        _ = Path(tmpdir)
        spec = build_object_store_poc()
        s3_store = {
            (
                S3_BUCKET,
                S3_KEY,
            ): b'trade_date,symbol,close\n2026-01-02,600000.SH,10.5\n2026-01-02,000001.SZ,12.6\n'
        }
        oss_store = {}
        ftp_store = {}
        io_manager = _build_io_manager(s3_store, oss_store, ftp_store)
        run_result = run_pipeline_with_io(spec, io_manager)
        payload = {
            'name': spec.name,
            'rows_in': len(run_result.datasets['bars_rows']),
            'rows_out': {
                'load_oss': run_result.results.get('load_oss'),
                'load_ftp': run_result.results.get('load_ftp'),
            },
            'sinks_written': {
                'oss': OSS_OBJECT_KEY in oss_store,
                'ftp': FTP_OBJECT_KEY in ftp_store,
            },
            'mermaid': export_mermaid(spec),
        }
        payload['steps'] = (
            'extract_bars',
            'parse_bars',
            'load_oss',
            'load_ftp',
        )
        return payload
