"""Run context helpers for data platform examples."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime
from datetime import timezone
from typing import Optional
from typing import Union

from di_effect_data.runtime import RunContext

# ============================================================================
# Exports
# ============================================================================

__all__ = ['as_of_ts_from_context', 'build_run_context']

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ASSET_CLASS = 'equity'
DEFAULT_CALENDAR_ID = 'SSE'
DEFAULT_FREQUENCY = '1d'
DEFAULT_MARKET = 'cn'
DEFAULT_MODE = 'backfill'
DEFAULT_SYMBOLOGY_ID = 'INTERNAL_V1'
DEFAULT_UNIVERSE_ID = 'ALL'

# ============================================================================
# Public API
# ============================================================================


def build_run_context(  # noqa: PLR0913 - data-platform run context parameters
    *,
    trade_date: Union[str, datetime, date],
    run_id: Optional[str] = None,
    mode: str = DEFAULT_MODE,
    market: str = DEFAULT_MARKET,
    asset_class: str = DEFAULT_ASSET_CLASS,
    frequency: str = DEFAULT_FREQUENCY,
    universe_id: str = DEFAULT_UNIVERSE_ID,
    calendar_id: str = DEFAULT_CALENDAR_ID,
    symbology_id: str = DEFAULT_SYMBOLOGY_ID,
    dataset_version: Optional[str] = None,
    session_id: Optional[str] = None,
) -> RunContext:
    """Build a RunContext with example-friendly defaults."""
    as_of = _parse_trade_date(trade_date)
    run_id_value = run_id or f'run_{as_of.strftime("%Y-%m-%d")}'
    return RunContext(
        run_id=run_id_value,
        mode=mode,
        as_of=as_of,
        market=market,
        asset_class=asset_class,
        frequency=frequency,
        universe_id=universe_id,
        calendar_id=calendar_id,
        symbology_id=symbology_id,
        dataset_version=dataset_version,
        session_id=session_id,
    )


def as_of_ts_from_context(run_context: RunContext) -> str:
    """Return the as-of timestamp as an ISO string."""
    if not isinstance(run_context, RunContext):
        raise TypeError('run_context must be a RunContext')
    return run_context.as_of.strftime('%Y-%m-%dT%H:%M:%S')


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_trade_date(value: Union[str, datetime, date]) -> datetime:
    """Parse trade date into an aware datetime."""
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, date):
        parsed = datetime(value.year, value.month, value.day, tzinfo=timezone.utc)
    elif isinstance(value, str):
        parsed = _parse_date_str(value)
    else:
        raise TypeError('trade_date must be a date, datetime, or ISO date string')
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _parse_date_str(value: str) -> datetime:
    """Parse a date string."""
    for fmt in ('%Y-%m-%dT%H:%M:%S', '%Y-%m-%d'):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    raise ValueError(f'Unsupported trade_date format: {value!r}')
