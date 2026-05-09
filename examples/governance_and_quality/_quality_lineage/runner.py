"""Runner for the quality lineage example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping

from di_effect_core.graph.lineage import LineageGraph
from di_effect_core.optional.core import optional_available
from di_effect_data.artifacts.snapshots.data_map import build_data_map_snapshot
from di_effect_data.quality.engines import _GREAT_EXPECTATIONS
from di_effect_data.quality.engines import _SODA_CORE
from examples.governance_and_quality._quality_lineage.constants import ARTIFACTS_DIRNAME
from examples.governance_and_quality._quality_lineage.constants import CHECKPOINT_PATH
from examples.governance_and_quality._quality_lineage.constants import DEFAULT_TRADE_DATE
from examples.governance_and_quality._quality_lineage.constants import SNAPSHOT_TIME
from examples.governance_and_quality._quality_lineage.data import sample_rows
from examples.governance_and_quality._quality_lineage.quality import builtin_quality
from examples.governance_and_quality._quality_lineage.quality import great_expectations_quality
from examples.governance_and_quality._quality_lineage.quality import soda_quality
from examples.quant_scenarios._daily_factor_pipeline._pipeline.pipelines import (
    _build_quant_daily_pipeline,
)
from examples.solutions.data_platform._shared._artifact_io import write_json
from examples.solutions.data_platform._shared._runtime_environment import cleanup_artifacts_dir
from examples.solutions.data_platform._shared._runtime_environment import resolve_e2e_artifacts_dir

# ============================================================================
# Private Helpers
# ============================================================================


def _build_quality_lineage_payload() -> Dict[str, object]:
    """Build quality lineage payload."""
    spec = _build_quant_daily_pipeline(
        checkpoint_path=Path(CHECKPOINT_PATH),
        trade_date=DEFAULT_TRADE_DATE,
    )
    snapshot = build_data_map_snapshot(spec, snapshot_time=SNAPSHOT_TIME)
    lineage = LineageGraph()
    for edge in snapshot.get('lineage', []):
        if not isinstance(edge, Mapping):
            continue
        lineage.add(edge.get('from'), edge.get('to'), metadata={'pipeline': spec.name})

    rows = sample_rows()
    builtin_report = builtin_quality(rows)
    ge_available = optional_available(_GREAT_EXPECTATIONS)
    soda_available = optional_available(_SODA_CORE)
    ge_report = None
    soda_report = None
    ge_error = None
    soda_error = None
    if ge_available:
        try:
            ge_report = great_expectations_quality(rows)
        except (AttributeError, RuntimeError, TypeError, ValueError) as exc:
            ge_error = str(exc)
    if soda_available:
        try:
            soda_report = soda_quality(rows)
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
    """Run quality lineage poc."""
    artifacts_dir, keep = resolve_e2e_artifacts_dir(ARTIFACTS_DIRNAME, keep_default=True)
    payload = _build_quality_lineage_payload()
    write_json(artifacts_dir / 'data_map_snapshot.json', payload['data_map_snapshot'])
    write_json(artifacts_dir / 'lineage_graph.json', payload['lineage'])
    write_json(artifacts_dir / 'quality_reports.json', payload['quality'])
    payload['artifacts_dir'] = str(artifacts_dir)
    if not keep:
        cleanup_artifacts_dir(artifacts_dir)
    return payload
