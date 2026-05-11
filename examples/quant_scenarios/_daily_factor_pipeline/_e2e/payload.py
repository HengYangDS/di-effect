"""Payload assembly for the quant daily factor example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_data.pipeline.plan.render import export_mermaid
from examples.quant_scenarios._daily_factor_pipeline._e2e.state import _E2EPayloadParts
from examples.quant_scenarios._daily_factor_pipeline._e2e.state import _E2ERunState

# ============================================================================
# Private Helpers
# ============================================================================


def _build_e2e_payload(*, state: _E2ERunState, parts: _E2EPayloadParts) -> Dict[str, object]:
    """Build e2e payload."""
    return {
        'name': parts.spec.name,
        'edges': parts.spec.edges,
        'mermaid': export_mermaid(parts.spec),
        'rows_in': len(parts.result.datasets.get('daily_snapshot') or []),
        'cdc_events': len(parts.result.datasets.get('cdc_events') or []),
        'zipper_rows': len(parts.expanded_zipper),
        'factor_rows': len(parts.factor_rows),
        'factor_stats': dict(parts.factor_stats),
        'quality_snapshot': dict(parts.quality_snapshot),
        'quality_factor': dict(parts.quality_factor),
        'as_of_ts': state.as_of_ts,
        'checkpoint': parts.result.datasets.get('cdc_checkpoint') or {},
        'watermark': parts.result.datasets.get('cdc_watermark') or {},
        'zipper_sample': parts.expanded_zipper[:3],
        'factor_sample': parts.factor_rows[:3],
        'sinks_written': {
            'zipper': (state.base_dir / 'a_share_daily_zipper.json').exists() or state.ddb_enabled,
            'factor_csv': (state.base_dir / 'a_share_factor_daily.csv').exists(),
            'checkpoint': (state.base_dir / 'cdc_checkpoint.json').exists(),
            'watermark': (state.base_dir / 'cdc_watermark.json').exists(),
            'quality_snapshot': (state.base_dir / 'quality_snapshot.json').exists(),
            'quality_factor': (state.base_dir / 'quality_factor.json').exists(),
        },
        'airflow_export': dict(parts.airflow_payload),
        'code_artifacts': dict(parts.code_artifacts_info),
        'dolphindb': {'enabled': state.ddb_enabled, 'error': parts.ddb_error},
        'artifacts_dir': str(state.base_dir),
    }
