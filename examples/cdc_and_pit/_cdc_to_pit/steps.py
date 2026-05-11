"""Pipeline steps for the CDC-to-PIT example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping

from di_effect_data.cdc.state.checkpoint import build_checkpoint
from di_effect_data.cdc.state.zipper import merge_cdc_events
from di_effect_data.pipeline.dsl.steps import step
from examples.cdc_and_pit._cdc_to_pit.types import Event
from examples.cdc_and_pit._cdc_to_pit.types import Row

# ============================================================================
# Public API
# ============================================================================


@step(name='merge_zipper', inputs=('bars_cdc',), outputs=('merge_output',))
def merge_zipper(events: List[Event]) -> Dict[str, object]:
    """Merge CDC events into a zipper snapshot."""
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
