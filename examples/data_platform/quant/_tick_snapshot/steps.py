"""Pipeline steps for the tick snapshot example."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable

from di_effect_data.pipeline.dsl.steps import step
from examples.data_platform.quant._tick_snapshot.types import Row

# ============================================================================
# Public API
# ============================================================================


@step(inputs=('ticks', 'snapshots'), outputs=('micro_features',))
def compute_micro_features(ticks: Iterable[Row], snapshots: Iterable[Row]) -> list[Row]:
    """Compute microstructure features from ticks and snapshots."""
    snapshot_index: dict[str, Row] = {}
    for row in snapshots:
        snapshot_index[str(row['symbol'])] = row

    output: list[Row] = []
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
