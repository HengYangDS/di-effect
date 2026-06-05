"""Pipeline steps for the binlog CDC PIT example."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_data.cdc.state.checkpoint import build_checkpoint
from di_effect_data.cdc.state.metrics import compute_cdc_metrics
from di_effect_data.pipeline.dsl.steps import step
from examples.data_platform.cdc_pit._binlog_realtime.events import _filter_table_events
from examples.data_platform.cdc_pit._binlog_realtime.events import _merge_table_events
from examples.data_platform.cdc_pit._binlog_realtime.events import _select_checkpoint
from examples.data_platform.cdc_pit._binlog_realtime.events import _select_zipper
from examples.data_platform.cdc_pit._binlog_realtime.types import Event
from examples.data_platform.cdc_pit._binlog_realtime.types import Row

# ============================================================================
# Private Helpers
# ============================================================================


@step(name='route_events', inputs=('cdc_events',), outputs=('routed_events',))
def _route_events(events: list[Event]) -> dict[str, list[Event]]:
    """Route events."""
    return {
        'daily_bars': _filter_table_events(events, 'daily_bars'),
        'fundamentals': _filter_table_events(events, 'fundamentals'),
    }


@step(name='merge_daily_bars_zipper', inputs=('routed_events',), outputs=('bars_merge',))
def _merge_daily_bars_zipper(routed: Mapping[str, list[Event]]) -> dict[str, object]:
    """Merge daily bars zipper."""
    return _merge_table_events(routed.get('daily_bars', []), 'daily_bars')


@step(name='merge_fundamentals_zipper', inputs=('routed_events',), outputs=('fundamentals_merge',))
def _merge_fundamentals_zipper(routed: Mapping[str, list[Event]]) -> dict[str, object]:
    """Merge fundamentals zipper."""
    return _merge_table_events(routed.get('fundamentals', []), 'fundamentals')


@step(name='select_daily_bars_zipper', inputs=('bars_merge',), outputs=('daily_bars_zipper',))
def _select_daily_bars_zipper(payload: Mapping[str, object]) -> list[Row]:
    """Select daily bars zipper."""
    return _select_zipper(payload)


@step(
    name='select_daily_bars_checkpoint', inputs=('bars_merge',), outputs=('daily_bars_checkpoint',)
)
def _select_daily_bars_checkpoint(payload: Mapping[str, object]) -> dict[str, object]:
    """Select daily bars checkpoint."""
    return _select_checkpoint(payload)


@step(
    name='select_fundamentals_zipper',
    inputs=('fundamentals_merge',),
    outputs=('fundamentals_zipper',),
)
def _select_fundamentals_zipper(payload: Mapping[str, object]) -> list[Row]:
    """Select fundamentals zipper."""
    return _select_zipper(payload)


@step(
    name='select_fundamentals_checkpoint',
    inputs=('fundamentals_merge',),
    outputs=('fundamentals_checkpoint',),
)
def _select_fundamentals_checkpoint(payload: Mapping[str, object]) -> dict[str, object]:
    """Select fundamentals checkpoint."""
    return _select_checkpoint(payload)


@step(name='select_metrics', inputs=('cdc_events',), outputs=('cdc_metrics',))
def _select_metrics(events: list[Event]) -> dict[str, object]:
    """Select metrics."""
    return compute_cdc_metrics(events)


@step(name='select_stream_checkpoint', inputs=('cdc_events',), outputs=('stream_checkpoint',))
def _select_stream_checkpoint(events: list[Event]) -> dict[str, object]:
    """Select stream checkpoint."""
    return build_checkpoint(events, table='binlog')
