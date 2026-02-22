"""A-share multi-sink fan-out PoC for the data platform DSL."""

# ============================================================================
# Imports
# ============================================================================

import tempfile
from pathlib import Path
from typing import Dict
from typing import List

from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.io_spec.files import file_sink
from di_effect_data.io_spec.files import file_source
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import extract_step
from di_effect_data.pipeline.steps import load_step
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_dataeng.io_connectors.registry import register_file_io
from examples.solutions.data_platform._shared._io_utils import write_csv
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Config
# ============================================================================

Row = Dict[str, object]

# ============================================================================
# Public API
# ============================================================================


def build_multi_sink_poc(base_dir: Path) -> PipelineSpec:
    """Build the multi-sink pipeline spec rooted at the provided base directory."""
    return _build_multi_sink_poc(base_dir)


# ============================================================================
# Helpers
# ============================================================================


def _build_io_manager() -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_file_io(manager)
    return manager


@step(name='transform_bars', inputs=('bars_raw',), outputs=('bars_features',))
def _transform_bars(rows: List[Row]) -> List[Row]:
    return [
        {
            'trade_date': row['trade_date'],
            'symbol': row['symbol'],
            'close': row['close'],
            'ret': round(float(row['close']) / float(row['open']) - 1.0, 6),
        }
        for row in rows
    ]


def _build_multi_sink_poc(base_dir: Path) -> PipelineSpec:
    run_context = build_run_context(trade_date='2026-01-02')
    source = file_source(
        path=str(base_dir / 'a_share_daily_raw.csv'),
        fmt='csv',
        params={'infer_types': True},
    )
    sink_csv = file_sink(path=str(base_dir / 'a_share_daily_features.csv'), fmt='csv')
    sink_json = file_sink(path=str(base_dir / 'a_share_daily_features.json'), fmt='json')

    extract = extract_step(
        name='extract_bars',
        source=source,
        outputs=('bars_raw',),
    )
    load_csv = load_step(
        name='load_csv',
        inputs=('bars_features',),
        sink=sink_csv,
    )
    load_json = load_step(
        name='load_json',
        inputs=('bars_features',),
        sink=sink_json,
    )

    builder = pipeline(
        'a_share_daily_multi_sink',
        run_context=run_context,
        require_run_context=True,
    ).steps(extract, _transform_bars, load_csv, load_json)
    return builder.build()


def _run_multi_sink_etl() -> Dict[str, object]:
    with tempfile.TemporaryDirectory() as tmpdir:
        base_dir = Path(tmpdir)
        source_path = base_dir / 'a_share_daily_raw.csv'
        write_csv(
            source_path,
            [
                {'trade_date': '2026-01-02', 'symbol': '600000.SH', 'open': 10.0, 'close': 10.5},
                {'trade_date': '2026-01-02', 'symbol': '000001.SZ', 'open': 12.0, 'close': 12.6},
            ],
        )
        io_manager = _build_io_manager()
        spec = _build_multi_sink_poc(base_dir)
        run_result = run_pipeline_with_io(spec, io_manager)
        csv_path = base_dir / 'a_share_daily_features.csv'
        json_path = base_dir / 'a_share_daily_features.json'
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': len(run_result.datasets['bars_raw']),
            'rows_out': {
                'load_csv': run_result.results.get('load_csv'),
                'load_json': run_result.results.get('load_json'),
            },
            'sinks_written': {
                'csv': csv_path.exists(),
                'json': json_path.exists(),
            },
        }


def _build_multi_sink_payload() -> Dict[str, object]:
    payload = _run_multi_sink_etl()
    payload['steps'] = (
        'extract_bars',
        'transform_bars',
        'load_csv',
        'load_json',
    )
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_multi_sink_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print(payload['mermaid'])


if __name__ == '__main__':
    main()
