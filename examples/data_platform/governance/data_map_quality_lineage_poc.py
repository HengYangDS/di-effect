"""Data map + lineage + quality engine PoC (A-share daily)."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Tuple

from di_effect_core.optional.core import optional_available
from di_effect_data.data_map import build_data_map_snapshot
from di_effect_dataeng.checks import resolve_quality_checks
from di_effect_dataeng.quality import run_quality_checks
from di_effect_dataeng.quality.engines import _GREAT_EXPECTATIONS
from di_effect_dataeng.quality.engines import _SODA_CORE
from di_effect_dataeng.quality.engines import run_great_expectations_checks
from di_effect_dataeng.quality.engines import run_soda_checks
from di_effect_governance.lineage import LineageGraph
from examples.data_platform._shared._io_utils import write_json
from examples.data_platform.e2e.quant_daily_e2e import build_quant_daily_pipeline

# ============================================================================
# Config
# ============================================================================

Row = Dict[str, object]

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_E2E_ARTIFACTS_DIR = REPO_ROOT / 'var' / 'artifacts' / 'e2e'

# ============================================================================
# Helpers
# ============================================================================


def _env(name: str, default: str = '') -> str:
    """Internal helper for env."""
    value = os.getenv(name)
    if value:
        return value
    return default


def _env_bool(name: str, default: bool = False) -> bool:
    """Internal helper for env bool."""
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _resolve_artifacts_dir() -> Tuple[Path, bool]:
    """Resolve artifacts dir."""
    base = _env('DI_EFFECT_E2E_ARTIFACTS_DIR')
    if not base:
        base = str(DEFAULT_E2E_ARTIFACTS_DIR)
    path = Path(base) / 'data_map_quality_lineage'
    path.mkdir(parents=True, exist_ok=True)
    keep = _env_bool('DI_EFFECT_E2E_KEEP_ARTIFACTS', default=True)
    return path, keep


def _sample_rows() -> List[Row]:
    """Internal helper for sample rows."""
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
    """Internal helper for builtin quality."""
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
    """Internal helper for great expectations quality."""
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
    """Internal helper for soda quality."""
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


def build_quality_lineage_payload() -> Dict[str, object]:
    spec = build_quant_daily_pipeline(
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


def run_quality_lineage_poc() -> Dict[str, object]:
    artifacts_dir, keep = _resolve_artifacts_dir()
    payload = build_quality_lineage_payload()
    write_json(artifacts_dir / 'data_map_snapshot.json', payload['data_map_snapshot'])
    write_json(artifacts_dir / 'lineage_graph.json', payload['lineage'])
    write_json(artifacts_dir / 'quality_reports.json', payload['quality'])
    payload['artifacts_dir'] = str(artifacts_dir)
    if not keep:
        for path in artifacts_dir.iterdir():
            if path.is_file():
                path.unlink()
        artifacts_dir.rmdir()
    return payload


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    payload = run_quality_lineage_poc()
    print('name:', payload['name'])
    print('datasets:', payload['datasets'])
    print('lineage_edges:', payload['lineage_edges'])
    print('quality_builtin_ok:', payload['quality']['builtin']['ok'])
    print('quality_ge_available:', payload['quality']['great_expectations']['available'])
    print('quality_soda_available:', payload['quality']['soda_core']['available'])
    print('artifacts_dir:', payload['artifacts_dir'])
