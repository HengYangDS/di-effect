"""A-share object store ingestion PoC with stubbed S3/OSS/FTP clients."""

# ============================================================================
# Imports
# ============================================================================

import csv
import tempfile
from io import StringIO
from pathlib import Path
from typing import ClassVar
from typing import Dict
from typing import List

from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.io_spec.object_store import ftp_sink
from di_effect_data.io_spec.object_store import oss_sink
from di_effect_data.io_spec.object_store import s3_source
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.steps import extract_step
from di_effect_data.pipeline.steps import load_step
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_dataeng.io_connectors.registry import register_object_store_io
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Public API
# ============================================================================


def build_object_store_payload() -> Dict[str, object]:
    """Build the object-store ingestion payload with stubbed IO clients."""
    with tempfile.TemporaryDirectory() as tmpdir:
        _ = Path(tmpdir)
        payload = _build_object_store_poc(Path(tmpdir))
        payload['steps'] = (
            'extract_bars',
            'parse_bars',
            'load_oss',
            'load_ftp',
        )
        return payload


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


class _FakeOssObject:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload


class _FakeOssBucket:
    def __init__(self, store):
        self.store = store

    def get_object(self, key):
        return _FakeOssObject(self.store[key])

    def put_object(self, key, payload):
        self.store[key] = payload


class _FakeFTP:
    store: ClassVar[Dict[str, bytes]] = {}

    def connect(self, host, port, timeout=None):
        self._host = host
        self._port = port
        self._timeout = timeout

    def login(self, user=None, passwd=None):
        self._user = user
        self._passwd = passwd

    def retrbinary(self, cmd, callback):
        key = cmd.split(' ', 1)[1]
        callback(self.store[key])

    def storbinary(self, cmd, fileobj):
        key = cmd.split(' ', 1)[1]
        self.store[key] = fileobj.read()

    def quit(self):
        return None


@step(name='parse_bars', inputs=('bars_raw',), outputs=('bars_rows',))
def _parse_bars(raw: object) -> List[Dict[str, object]]:
    if isinstance(raw, list):
        return [
            {
                'trade_date': str(row['trade_date']),
                'symbol': str(row['symbol']),
                'close': float(row['close']),
            }
            for row in raw
        ]
    if not isinstance(raw, (bytes, bytearray, memoryview)):
        raise TypeError('bars_raw must be bytes or list')
    text = bytes(raw).decode('utf-8')
    reader = csv.DictReader(StringIO(text))
    rows = []
    for row in reader:
        rows.append(
            {
                'trade_date': str(row['trade_date']),
                'symbol': str(row['symbol']),
                'close': float(row['close']),
            }
        )
    return rows


def _build_io_manager(s3_store, oss_store, ftp_store) -> IOManager:
    """Build io manager."""
    _FakeFTP.store = ftp_store
    manager = IOManager()
    register_object_store_io(
        manager,
        s3_client=_FakeS3Client(s3_store),
        oss_bucket=_FakeOssBucket(oss_store),
        ftp_class=_FakeFTP,
    )
    return manager


def _build_object_store_poc(_base_dir: Path) -> Dict[str, object]:
    run_context = build_run_context(trade_date='2026-01-02')
    source = s3_source(uri='s3://demo-bucket/a_share_daily.csv', fmt='csv')
    sink_oss = oss_sink(uri='oss://warehouse/a_share_daily.json', fmt='json')
    sink_ftp = ftp_sink(
        uri='ftp://admin:ChangeMe_123!@localhost/a_share_daily.json',
        fmt='json',
    )

    extract = extract_step(name='extract_bars', source=source, outputs=('bars_raw',))
    load_oss = load_step(name='load_oss', inputs=('bars_rows',), sink=sink_oss)
    load_ftp = load_step(name='load_ftp', inputs=('bars_rows',), sink=sink_ftp)

    spec = (
        pipeline(
            'a_share_object_store_ingestion',
            run_context=run_context,
            require_run_context=True,
        )
        .steps(extract, _parse_bars, load_oss, load_ftp)
        .build()
    )

    s3_store = {
        (
            'demo-bucket',
            'a_share_daily.csv',
        ): b'trade_date,symbol,close\n2026-01-02,600000.SH,10.5\n2026-01-02,000001.SZ,12.6\n'
    }
    oss_store = {}
    ftp_store = {}
    io_manager = _build_io_manager(s3_store, oss_store, ftp_store)
    run_result = run_pipeline_with_io(spec, io_manager)

    return {
        'name': spec.name,
        'rows_in': len(run_result.datasets['bars_rows']),
        'rows_out': {
            'load_oss': run_result.results.get('load_oss'),
            'load_ftp': run_result.results.get('load_ftp'),
        },
        'sinks_written': {
            'oss': 'a_share_daily.json' in oss_store,
            'ftp': 'a_share_daily.json' in ftp_store,
        },
        'mermaid': export_mermaid(spec),
    }


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    payload = build_object_store_payload()
    print('name:', payload['name'])
    print('rows_in:', payload['rows_in'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print(payload['mermaid'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
