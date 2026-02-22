"""A-share high-frequency tick/snapshot example (optional)."""

# ============================================================================
# Imports
# ============================================================================

import json
import shutil
import tempfile
from pathlib import Path
from typing import Dict
from typing import Iterable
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
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Config
# ============================================================================

Row = Dict[str, object]

# ============================================================================
# Public API
# ============================================================================


@step(inputs=('ticks', 'snapshots'), outputs=('micro_features',))
def compute_micro_features(ticks: Iterable[Row], snapshots: Iterable[Row]) -> List[Row]:
    """Compute microstructure features from ticks and snapshots."""
    snapshot_index: Dict[str, Row] = {}
    for row in snapshots:
        snapshot_index[str(row['symbol'])] = row

    output: List[Row] = []
    for tick in ticks:
        symbol = str(tick['symbol'])
        snap = snapshot_index.get(symbol)
        bid = float(snap.get('bid')) if snap else float(tick.get('bid', 0.0))
        ask = float(snap.get('ask')) if snap else float(tick.get('ask', 0.0))
        spread = ask - bid
        output.append(
            {
                'ts': tick['ts'],
                'symbol': symbol,
                'price': tick['price'],
                'spread': round(spread, 6),
                'mid': round((ask + bid) / 2.0, 6),
            }
        )
    return output


def build_a_share_tick_snapshot_poc(base_dir: Path) -> PipelineSpec:
    """Build the tick snapshot pipeline spec rooted at the provided base directory."""
    run_context = build_run_context(trade_date='2024-01-02', frequency='tick')
    tick_source = file_source(path=str(base_dir / 'ticks.jsonl'), fmt='jsonl')
    snapshot_source = file_source(path=str(base_dir / 'snapshots.jsonl'), fmt='jsonl')
    output_dir = base_dir / 'out'
    output_dir.mkdir(parents=True, exist_ok=True)

    ticks = extract_step(
        name='extract_ticks',
        source=tick_source,
        outputs=('ticks',),
    )
    snapshots = extract_step(
        name='extract_snapshots',
        source=snapshot_source,
        outputs=('snapshots',),
    )
    sink = load_step(
        name='load_micro_features',
        inputs=('micro_features',),
        sink=file_sink(path=str(output_dir / 'micro_features.csv'), fmt='csv'),
    )

    builder = pipeline(
        'a_share_tick_snapshot',
        run_context=run_context,
        require_run_context=True,
    ).steps(ticks, snapshots, compute_micro_features, sink)
    return builder.build()


def run_a_share_tick_snapshot_poc() -> Dict[str, object]:
    """Run the tick snapshot pipeline and return the execution payload."""
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        _bootstrap_files(base_dir)
        io_manager = _build_io_manager()
        spec = build_a_share_tick_snapshot_poc(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        output_dir = base_dir / 'out'
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': len(result.datasets['ticks']),
            'feature_rows': len(result.datasets['micro_features']),
            'sinks_written': {
                'micro_features_csv': (output_dir / 'micro_features.csv').exists(),
            },
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def build_a_share_tick_snapshot_payload() -> Dict[str, object]:
    """Build the demo payload for the tick snapshot example."""
    return run_a_share_tick_snapshot_poc()


# ============================================================================
# Helpers
# ============================================================================


def _write_jsonl(path: Path, rows: Iterable[Row]) -> None:
    """Write jsonl."""
    with path.open('w', encoding='utf-8') as handle:
        for row in rows:
            handle.write(json.dumps(row))
            handle.write('\n')


def _bootstrap_files(base_dir: Path) -> None:
    """Bootstrap files."""
    ticks = [
        {
            'ts': '2024-01-02 09:31:00',
            'symbol': '000001.SZ',
            'price': 10.0,
            'volume': 100,
            'bid': 9.99,
            'ask': 10.01,
        },
        {
            'ts': '2024-01-02 09:31:01',
            'symbol': '000001.SZ',
            'price': 10.02,
            'volume': 200,
            'bid': 10.01,
            'ask': 10.03,
        },
        {
            'ts': '2024-01-02 09:31:00',
            'symbol': '600000.SH',
            'price': 12.0,
            'volume': 150,
            'bid': 11.99,
            'ask': 12.01,
        },
    ]
    snapshots = [
        {'ts': '2024-01-02 09:31:00', 'symbol': '000001.SZ', 'bid': 9.99, 'ask': 10.01},
        {'ts': '2024-01-02 09:31:00', 'symbol': '600000.SH', 'bid': 11.99, 'ask': 12.01},
    ]
    _write_jsonl(base_dir / 'ticks.jsonl', ticks)
    _write_jsonl(base_dir / 'snapshots.jsonl', snapshots)


def _build_io_manager() -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_file_io(manager)
    return manager


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    payload = build_a_share_tick_snapshot_payload()
    for key, value in payload.items():
        print(key, value)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
