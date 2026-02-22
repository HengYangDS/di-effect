"""A-share fundamentals DB + object store ETL PoC for the data platform DSL."""

# ============================================================================
# Imports
# ============================================================================

import csv
import shutil
import tempfile
from io import StringIO
from pathlib import Path
from typing import Dict
from typing import List

from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.io_spec.object_store import s3_sink
from di_effect_data.io_spec.object_store import s3_source
from di_effect_data.io_spec.rdbms import rdbms_sink
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import extract_step
from di_effect_data.pipeline.steps import load_step
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_dataeng.io_connectors.registry import register_object_store_io
from di_effect_dataeng.io_connectors.registry import register_rdbms_io
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Config
# ============================================================================

Row = Dict[str, object]

# ============================================================================
# Public API
# ============================================================================


def build_object_store_to_db_poc(base_dir: Path) -> PipelineSpec:
    """Build the object-store-to-DB pipeline spec rooted at the provided base directory."""
    return _build_object_store_to_db_poc(base_dir)


def build_db_to_object_store_poc(base_dir: Path) -> PipelineSpec:
    """Build the DB-to-object-store pipeline spec rooted at the provided base directory."""
    return _build_db_to_object_store_poc(base_dir)


# ============================================================================
# Helpers
# ============================================================================


class _FakeBody:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload


class _FakeS3Client:
    def __init__(self, store):
        self.store = store

    def get_object(self, *, Bucket, Key):  # noqa: N803 - S3-style args
        return {'Body': _FakeBody(self.store[(Bucket, Key)])}

    def put_object(self, *, Bucket, Key, Body):  # noqa: N803 - S3-style args
        self.store[(Bucket, Key)] = Body


def _build_io_manager(s3_store) -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_object_store_io(manager, s3_client=_FakeS3Client(s3_store))
    register_rdbms_io(manager)
    return manager


@step(
    name='transform_fundamentals', inputs=('fundamentals_rows',), outputs=('fundamentals_curated',)
)
def _transform_fundamentals(rows: List[Row]) -> List[Row]:
    return [
        {
            'symbol': row['symbol'],
            'report_end': row['report_end'],
            'net_income': row['net_income'],
            'net_income_k': round(row['net_income'] / 1000.0, 3),
        }
        for row in rows
    ]


@step(name='prepare_export', inputs=('fundamentals_curated',), outputs=('fundamentals_export',))
def _prepare_export(rows: List[Row]) -> List[Row]:
    return [
        {
            'symbol': row['symbol'],
            'report_end': row['report_end'],
            'net_income': row['net_income'],
            'net_income_k': row['net_income_k'],
        }
        for row in rows
    ]


def _build_object_store_to_db_poc(base_dir: Path) -> PipelineSpec:
    run_context = build_run_context(trade_date='2024-01-02')
    source = s3_source(uri='s3://demo-bucket/a_share_fundamentals_raw.csv', fmt='csv')
    sink = rdbms_sink(
        table='a_share_fundamentals',
        database=str(base_dir / 'warehouse.db'),
        mode='overwrite',
    )

    @step(inputs=('fundamentals_raw',), outputs=('fundamentals_rows',))
    def parse_fundamentals(raw: object) -> List[Row]:
        if isinstance(raw, list):
            return [
                {
                    'symbol': str(row['symbol']),
                    'report_end': str(row['report_end']),
                    'net_income': float(row['net_income']),
                }
                for row in raw
            ]
        if not isinstance(raw, (bytes, bytearray, memoryview)):
            raise TypeError('fundamentals_raw must be bytes or list')
        reader = csv.DictReader(StringIO(bytes(raw).decode('utf-8')))
        return [
            {
                'symbol': str(row['symbol']),
                'report_end': str(row['report_end']),
                'net_income': float(row['net_income']),
            }
            for row in reader
        ]

    extract = extract_step(
        name='extract_fundamentals', source=source, outputs=('fundamentals_raw',)
    )
    load_db = load_step(name='load_db', inputs=('fundamentals_curated',), sink=sink)

    return (
        pipeline(
            'a_share_fundamentals_object_store_to_db',
            run_context=run_context,
            require_run_context=True,
        )
        .steps(extract, parse_fundamentals, _transform_fundamentals, load_db)
        .build()
    )


def _build_db_to_object_store_poc(base_dir: Path) -> PipelineSpec:
    run_context = build_run_context(trade_date='2024-01-02')
    source = rdbms_source(
        table='a_share_fundamentals',
        database=str(base_dir / 'warehouse.db'),
    )
    sink = s3_sink(uri='s3://demo-bucket/a_share_fundamentals_curated.json', fmt='json')

    extract = extract_step(name='extract_db', source=source, outputs=('fundamentals_curated',))
    load_object = load_step(name='load_object', inputs=('fundamentals_export',), sink=sink)

    return (
        pipeline(
            'a_share_fundamentals_db_to_object_store',
            run_context=run_context,
            require_run_context=True,
        )
        .steps(extract, _prepare_export, load_object)
        .build()
    )


def _run_db_object_store_etl() -> Dict[str, object]:
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        s3_store = {
            (
                'demo-bucket',
                'a_share_fundamentals_raw.csv',
            ): b'symbol,report_end,net_income\n600000.SH,2023-12-31,230000.0\n000001.SZ,2023-12-31,150000.0\n',
        }
        io_manager = _build_io_manager(s3_store)

        load_spec = _build_object_store_to_db_poc(base_dir)
        load_result = run_pipeline_with_io(load_spec, io_manager)

        export_spec = _build_db_to_object_store_poc(base_dir)
        export_result = run_pipeline_with_io(export_spec, io_manager)

        return {
            'object_to_db': {
                'name': load_spec.name,
                'rows_in': len(load_result.datasets['fundamentals_rows']),
                'rows_out': load_result.results.get('load_db'),
                'db_written': (base_dir / 'warehouse.db').exists(),
                'mermaid': export_mermaid(load_spec),
            },
            'db_to_object': {
                'name': export_spec.name,
                'rows_in': len(export_result.datasets['fundamentals_curated']),
                'rows_out': export_result.results.get('load_object'),
                'object_written': ('demo-bucket', 'a_share_fundamentals_curated.json') in s3_store,
                'mermaid': export_mermaid(export_spec),
            },
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def _build_db_object_store_payload() -> Dict[str, object]:
    payload = _run_db_object_store_etl()
    payload['object_to_db']['steps'] = (
        'extract_fundamentals',
        'parse_fundamentals',
        'transform_fundamentals',
        'load_db',
    )
    payload['db_to_object']['steps'] = (
        'extract_db',
        'prepare_export',
        'load_object',
    )
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_db_object_store_payload()
    print('object_to_db:', payload['object_to_db'])
    print('db_to_object:', payload['db_to_object'])


if __name__ == '__main__':
    main()
