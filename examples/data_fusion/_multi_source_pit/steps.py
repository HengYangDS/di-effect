"""Pipeline steps for the multi-source PIT example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping

from di_effect_data.cdc.multi_source import build_multi_source_cdc_payload
from di_effect_data.cdc.state.checkpoint import build_checkpoint
from di_effect_data.cdc.state.zipper import merge_cdc_events
from di_effect_data.pipeline.dsl.steps import step
from examples.data_fusion._multi_source_pit.types import Event
from examples.data_fusion._multi_source_pit.types import Row

# ============================================================================
# Public API
# ============================================================================


@step(name='normalize_events', inputs=('bars_rdbms', 'bars_csv'), outputs=('cdc_payload',))
def normalize_events(rdbms_rows: List[Row], csv_rows: List[Row]) -> Dict[str, object]:
    """Normalize multi-source bars into CDC payload."""
    return build_multi_source_cdc_payload(
        rdbms_rows,
        csv_rows,
        key_field='bar_id',
        ts_field='updated_at',
        source_field='source',
        after_fields=(
            'bar_id',
            'symbol',
            'trade_date',
            'open',
            'close',
            'volume',
            'vendor',
        ),
    )


@step(name='select_events', inputs=('cdc_payload',), outputs=('bars_cdc',))
def select_events(payload: Mapping[str, object]) -> List[Event]:
    """Select CDC events."""
    return list(payload.get('events') or [])


@step(name='select_metrics', inputs=('cdc_payload',), outputs=('cdc_metrics',))
def select_metrics(payload: Mapping[str, object]) -> Dict[str, object]:
    """Select CDC metrics payload."""
    return dict(payload.get('metrics') or {})


@step(name='merge_zipper', inputs=('bars_cdc',), outputs=('merge_output',))
def merge_zipper(events: List[Event]) -> Dict[str, object]:
    """Merge CDC events into zipper snapshot."""
    return {
        'zipper': merge_cdc_events(events),
        'checkpoint': build_checkpoint(events, table='a_share_daily_bars'),
    }


@step(name='select_zipper', inputs=('merge_output',), outputs=('bars_zipper',))
def select_zipper(payload: Mapping[str, object]) -> List[Row]:
    """Select zipper rows from merge payload."""
    return list(payload.get('zipper') or [])


@step(name='select_checkpoint', inputs=('merge_output',), outputs=('cdc_checkpoint',))
def select_checkpoint(payload: Mapping[str, object]) -> Dict[str, object]:
    """Select checkpoint payload from merge output."""
    return dict(payload.get('checkpoint') or {})
