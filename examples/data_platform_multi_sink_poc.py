"""Multi-sink fan-out ETL PoC for the data platform DSL."""

import csv
import json
import tempfile
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping

from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import io_pipeline
from di_effect_data.pipeline import PipelineSpec
from di_effect_data.pipeline import etl_fanout
from di_effect_data.pipeline import export_mermaid
from di_effect_data.pipeline import extract_step
from di_effect_data.pipeline import load_step
from di_effect_data.pipeline import step


Row = Dict[str, object]


def _write_csv(path: Path, rows: Iterable[Row]) -> None:
    rows = list(rows)
    if not rows:
        path.write_text('', encoding='utf-8')
        return
    fieldnames = list(rows[0].keys())
    with path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _read_csv(path: Path) -> List[Row]:
    with path.open('r', encoding='utf-8', newline='') as handle:
        reader = csv.DictReader(handle)
        return [
            {
                'order_id': int(row['order_id']),
                'amount': float(row['amount']),
            }
            for row in reader
        ]


def _write_json(path: Path, rows: Iterable[Row]) -> None:
    payload = list(rows)
    path.write_text(json.dumps(payload, indent=2), encoding='utf-8')


def _read_source(meta: Mapping[str, object]) -> List[Row]:
    if meta.get('source.format') != 'csv':
        raise ValueError('PoC only supports source.format=csv')
    path = Path(str(meta['source.path']))
    return _read_csv(path)


def _write_sink(meta: Mapping[str, object], rows: List[Row]) -> int:
    path = Path(str(meta['sink.path']))
    fmt = meta.get('sink.format')
    if fmt == 'csv':
        _write_csv(path, rows)
        return len(rows)
    if fmt == 'json':
        _write_json(path, rows)
        return len(rows)
    raise ValueError('PoC only supports sink.format=csv/json')


def _build_io_manager() -> IOManager:
    manager = IOManager()
    manager.register_source('file', _read_source)
    manager.register_sink('file', _write_sink)
    return manager


@step(inputs=('orders_raw',), outputs=('orders_curated',))
def transform_orders(rows: List[Row]) -> List[Row]:
    return [
        {
            'order_id': row['order_id'],
            'amount': row['amount'],
            'amount_taxed': round(row['amount'] * 1.1, 2),
        }
        for row in rows
    ]


def build_multi_sink_poc(base_dir: Path) -> PipelineSpec:
    source = {
        'type': 'file',
        'path': str(base_dir / 'orders_raw.csv'),
        'format': 'csv',
    }
    sink_csv = {
        'type': 'file',
        'path': str(base_dir / 'orders_curated.csv'),
        'format': 'csv',
    }
    sink_json = {
        'type': 'file',
        'path': str(base_dir / 'orders_curated.json'),
        'format': 'json',
    }

    extract = extract_step(
        name='extract_orders',
        source=source,
        outputs=('orders_raw',),
    )
    load_csv = load_step(
        name='load_csv',
        inputs=('orders_curated',),
        sink=sink_csv,
    )
    load_json = load_step(
        name='load_json',
        inputs=('orders_curated',),
        sink=sink_json,
    )

    return etl_fanout(
        'orders_multi_sink',
        extract,
        transform_orders,
        load_csv,
        load_json,
        upstream='transform_orders',
        downstreams=('load_csv', 'load_json'),
    )


def run_multi_sink_etl() -> Dict[str, object]:
    with tempfile.TemporaryDirectory() as tmpdir:
        base_dir = Path(tmpdir)
        source_path = base_dir / 'orders_raw.csv'
        _write_csv(
            source_path,
            [
                {'order_id': 1, 'amount': 10.0},
                {'order_id': 2, 'amount': 15.5},
            ],
        )
        io_manager = _build_io_manager()
        spec = build_multi_sink_poc(base_dir)
        run_result = io_pipeline(
            spec.name,
            io_manager,
            *spec.steps,
            fanout_upstream='transform_orders',
            fanout_downstreams=('load_csv', 'load_json'),
        )
        csv_path = base_dir / 'orders_curated.csv'
        json_path = base_dir / 'orders_curated.json'
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': len(run_result.datasets['orders_raw']),
            'rows_out': {
                'load_csv': run_result.results.get('load_csv'),
                'load_json': run_result.results.get('load_json'),
            },
            'sinks_written': {
                'csv': csv_path.exists(),
                'json': json_path.exists(),
            },
        }


def build_multi_sink_payload() -> Dict[str, object]:
    payload = run_multi_sink_etl()
    payload['steps'] = (
        'extract_orders',
        'transform_orders',
        'load_csv',
        'load_json',
    )
    return payload


if __name__ == '__main__':
    payload = build_multi_sink_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print(payload['mermaid'])
