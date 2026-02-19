"""RunContext helpers for data-platform examples."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from typing import Optional

from di_effect_data.runtime import RunContext

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'as_of_ts_from_context',
    'build_run_context',
]

# ============================================================================
# Config
# ============================================================================

_AS_OF_FORMAT = '%Y-%m-%dT%H:%M:%S'
_DEFAULT_AS_OF_TIME = '16:00:00'

# ============================================================================
# Helpers
# ============================================================================


def _parse_as_of(value: str) -> datetime:
    """Parse as of."""
    return datetime.strptime(value, _AS_OF_FORMAT).replace(tzinfo=timezone.utc)


def _default_as_of(trade_date: str) -> datetime:
    """Internal helper for default as of."""
    return datetime.strptime(f'{trade_date}T{_DEFAULT_AS_OF_TIME}', _AS_OF_FORMAT).replace(
        tzinfo=timezone.utc
    )


def build_run_context(  # noqa: PLR0913
    *,
    trade_date: str,
    market: str = 'CN-A',
    asset_class: str = 'equity',
    frequency: str = '1d',
    universe_id: str = 'CSI300',
    calendar_id: str = 'SSE',
    symbology_id: str = 'INTERNAL_V1',
    mode: str = 'backfill',
    run_id: Optional[str] = None,
    session_id: Optional[str] = None,
    dataset_version: Optional[str] = None,
    as_of_ts: Optional[str] = None,
) -> RunContext:
    as_of = _parse_as_of(as_of_ts) if as_of_ts else _default_as_of(trade_date)
    run_id = run_id or f'run_{trade_date}_001'
    return RunContext(
        run_id=run_id,
        mode=mode,
        as_of=as_of,
        market=market,
        asset_class=asset_class,
        frequency=frequency,
        universe_id=universe_id,
        calendar_id=calendar_id,
        symbology_id=symbology_id,
        session_id=session_id,
        dataset_version=dataset_version,
    )


def as_of_ts_from_context(context: RunContext) -> str:
    return context.as_of.strftime(_AS_OF_FORMAT)
