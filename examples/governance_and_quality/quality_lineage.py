"""Data map + lineage + quality engine PoC (A-share daily)."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping

from di_effect_core.optional.core import optional_available
from di_effect_data.data_map import build_data_map_snapshot
from di_effect_dataeng.checks import resolve_quality_checks
from di_effect_dataeng.quality.core import run_quality_checks
from di_effect_dataeng.quality.engines import _GREAT_EXPECTATIONS
from di_effect_dataeng.quality.engines import _SODA_CORE
from di_effect_dataeng.quality.engines import run_great_expectations_checks
from di_effect_dataeng.quality.engines import run_soda_checks
from di_effect_governance.lineage import LineageGraph
from examples.quant_scenarios._daily_factor_pipeline.pipeline import _build_quant_daily_pipeline
from examples.solutions.data_platform._shared._env_utils import cleanup_artifacts_dir
from examples.solutions.data_platform._shared._env_utils import resolve_e2e_artifacts_dir
from examples.solutions.data_platform._shared._io_utils import write_json

# ============================================================================
# Config
# ============================================================================

Row = Dict[str, object]

# ============================================================================
# Helpers
# ============================================================================


def _sample_rows() -> List[Row]:
    """Sample rows."""
    return [
        {
            'trade_date': '2026-01-02',
            'symbol': '600000.SH',
            'open': 10.0,
            'close': 10.2,
            'volume': 1000,
        },
        {
            'trade_date': '2026-01-02',
            'symbol': '000001.SZ',
            'open': 8.8,
            'close': 9.1,
            'volume': 1200,
        },
    ]


def _builtin_quality(rows: List[Row]) -> Dict[str, object]:
    """Return builtin quality."""
    checks = resolve_quality_checks(
        ('row_count', 'schema'),
        params={
            'row_count': {'min_rows': 1},
            'schema': {
                'expected': ['trade_date', 'symbol', 'open', 'close', 'volume'],
                'allow_extra': False,
            },
        },
    )
    return run_quality_checks(rows, checks).to_dict()


def _great_expectations_quality(rows: List[Row]) -> Dict[str, object]:
    """Return great expectations quality."""
    expectations = [
        {
            'expectation_type': 'expect_column_values_to_not_be_null',
            'kwargs': {'column': 'symbol'},
        },
        {
            'expectation_type': 'expect_column_values_to_be_between',
            'kwargs': {'column': 'close', 'min_value': 0},
        },
    ]
    report = run_great_expectations_checks(rows, expectations)
    return report.to_dict()


def _soda_quality(rows: List[Row]) -> Dict[str, object]:
    """Return soda quality."""
    checks_yaml = '\n'.join(
        [
            'checks for dataset:',
            '  - row_count > 0',
            '  - missing_count(symbol) = 0',
            '  - min(close) > 0',
        ]
    )
    report = run_soda_checks(rows, checks_yaml)
    return report.to_dict()


def _build_quality_lineage_payload() -> Dict[str, object]:
    spec = _build_quant_daily_pipeline(
        checkpoint_path=Path('snapshot_checkpoint.json'),
        trade_date='2026-01-02',
    )
    snapshot = build_data_map_snapshot(spec, snapshot_time='2026-01-02T09:30:00')
    lineage = LineageGraph()
    for edge in snapshot.get('lineage', []):
        if not isinstance(edge, Mapping):
            continue
        lineage.add(edge.get('from'), edge.get('to'), metadata={'pipeline': spec.name})

    rows = _sample_rows()
    builtin_report = _builtin_quality(rows)
    ge_available = optional_available(_GREAT_EXPECTATIONS)
    soda_available = optional_available(_SODA_CORE)
    ge_report = None
    soda_report = None
    ge_error = None
    soda_error = None
    if ge_available:
        try:
            ge_report = _great_expectations_quality(rows)
        except (AttributeError, RuntimeError, TypeError, ValueError) as exc:
            ge_error = str(exc)
    if soda_available:
        try:
            soda_report = _soda_quality(rows)
        except (AttributeError, RuntimeError, TypeError, ValueError) as exc:
            soda_error = str(exc)

    return {
        'name': spec.name,
        'datasets': len(snapshot.get('datasets', [])),
        'lineage_edges': len(lineage.edges()),
        'data_map_snapshot': snapshot,
        'lineage': [
            {'upstream': edge.upstream, 'downstream': edge.downstream, 'metadata': edge.metadata}
            for edge in lineage.edges()
        ],
        'quality': {
            'builtin': builtin_report,
            'great_expectations': {
                'available': ge_available,
                'report': ge_report,
                'error': ge_error,
            },
            'soda_core': {
                'available': soda_available,
                'report': soda_report,
                'error': soda_error,
            },
        },
    }


def _run_quality_lineage_poc() -> Dict[str, object]:
    artifacts_dir, keep = resolve_e2e_artifacts_dir('data_map_quality_lineage', keep_default=True)
    payload = _build_quality_lineage_payload()
    write_json(artifacts_dir / 'data_map_snapshot.json', payload['data_map_snapshot'])
    write_json(artifacts_dir / 'lineage_graph.json', payload['lineage'])
    write_json(artifacts_dir / 'quality_reports.json', payload['quality'])
    payload['artifacts_dir'] = str(artifacts_dir)
    if not keep:
        cleanup_artifacts_dir(artifacts_dir)
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _run_quality_lineage_poc()
    print('name:', payload['name'])
    print('datasets:', payload['datasets'])
    print('lineage_edges:', payload['lineage_edges'])
    print('quality_builtin_ok:', payload['quality']['builtin']['ok'])
    print('quality_ge_available:', payload['quality']['great_expectations']['available'])
    print('quality_soda_available:', payload['quality']['soda_core']['available'])
    print('artifacts_dir:', payload['artifacts_dir'])


if __name__ == '__main__':
    main()
