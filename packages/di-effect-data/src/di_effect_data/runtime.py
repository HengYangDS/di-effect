"""Runtime helpers shared across orchestration adapters.

Responsibility: Implement runtime helpers shared across orchestration adapters.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.normalize.sequence import normalize_choice
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str
from di_effect_core.result.base import Result
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AdapterContext',
    'RunContext',
    'unwrap_result',
]

# ============================================================================
# Types and Constants
# ============================================================================

_RUN_MODES = ('backfill', 'replay', 'incremental')

# ============================================================================
# Public API
# ============================================================================


@frozen
class RunContext:
    """Explicit run context for PIT and multi-market determinism.

    Attributes:
        run_id (str): Unique runtime identifier.
        mode (str): Runtime execution mode.
        as_of (datetime): Point-in-time timestamp for the run.
        market (str): Market identifier.
        asset_class (str): Asset class identifier.
        frequency (str): Data frequency token.
        universe_id (str): Universe identifier.
        calendar_id (str): Calendar identifier.
        symbology_id (str): Symbology identifier.
        dataset_version (Optional[str]): Optional dataset version token.
        session_id (Optional[str]): Optional session identifier.
    """

    run_id: str
    mode: str
    as_of: datetime
    market: str
    asset_class: str
    frequency: str
    universe_id: str
    calendar_id: str
    symbology_id: str
    dataset_version: Optional[str] = None
    session_id: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        """Validate and normalize run context fields.

        Raises:
            TypeError: If ``as_of`` is not a ``datetime`` instance.
        """
        object.__setattr__(self, 'run_id', normalize_non_empty_str(self.run_id, field='run_id'))
        object.__setattr__(
            self,
            'mode',
            normalize_choice(
                self.mode,
                field='mode',
                allowed=_RUN_MODES,
                missing_message='mode is required',
                invalid_message="mode must be one of backfill, replay, incremental (got '{value}')",
            ),
        )
        if not isinstance(self.as_of, datetime):
            raise TypeError('as_of must be a datetime')
        object.__setattr__(self, 'market', normalize_non_empty_str(self.market, field='market'))
        object.__setattr__(
            self, 'asset_class', normalize_non_empty_str(self.asset_class, field='asset_class')
        )
        object.__setattr__(
            self, 'frequency', normalize_non_empty_str(self.frequency, field='frequency')
        )
        object.__setattr__(
            self, 'universe_id', normalize_non_empty_str(self.universe_id, field='universe_id')
        )
        object.__setattr__(
            self, 'calendar_id', normalize_non_empty_str(self.calendar_id, field='calendar_id')
        )
        object.__setattr__(
            self, 'symbology_id', normalize_non_empty_str(self.symbology_id, field='symbology_id')
        )
        object.__setattr__(
            self,
            'dataset_version',
            normalize_optional_str(self.dataset_version, field='dataset_version'),
        )
        object.__setattr__(
            self,
            'session_id',
            normalize_optional_str(self.session_id, field='session_id'),
        )

    def to_payload(self) -> dict:
        """Return a JSON-friendly payload for adapters and audits.

        Returns:
            dict: JSON-friendly runtime payload.
        """
        return {
            'run_id': self.run_id,
            'mode': self.mode,
            'as_of': self.as_of.isoformat(),
            'market': self.market,
            'asset_class': self.asset_class,
            'frequency': self.frequency,
            'universe_id': self.universe_id,
            'calendar_id': self.calendar_id,
            'symbology_id': self.symbology_id,
            'dataset_version': self.dataset_version,
            'session_id': self.session_id,
        }


@frozen
class AdapterContext:
    """Runtime context passed into orchestration adapters.

    Attributes:
        run_id (Optional[str]): Optional upstream run identifier.
        task_id (Optional[str]): Optional adapter task identifier.
        schedule_time (Optional[str]): Optional scheduled execution time.
        attempt (int): Positive attempt number.
        upstream_tasks (Tuple[str, ...]): Normalized upstream task identifiers.
    """

    run_id: Optional[str] = None
    task_id: Optional[str] = None
    schedule_time: Optional[str] = None
    attempt: int = 1
    upstream_tasks: Tuple[str, ...] = field(factory=tuple)

    def __attrs_post_init__(self) -> None:
        """Validate and normalize adapter context fields.

        Raises:
            ValueError: If ``attempt`` is not a positive integer.
        """
        object.__setattr__(self, 'run_id', normalize_optional_str(self.run_id, field='run_id'))
        object.__setattr__(self, 'task_id', normalize_optional_str(self.task_id, field='task_id'))
        object.__setattr__(
            self, 'schedule_time', normalize_optional_str(self.schedule_time, field='schedule_time')
        )
        if not isinstance(self.attempt, int) or self.attempt < 1:
            raise ValueError('attempt must be a positive integer')
        tasks = self.upstream_tasks or ()
        object.__setattr__(
            self,
            'upstream_tasks',
            normalize_str_sequence(tasks, field='upstream_tasks'),
        )


def unwrap_result(result: Result[E, T]) -> T:
    """Return the value or raise when the Result is a Failure.

    Args:
        result (Result[E, T]): Result value to unwrap.

    Returns:
        T: Unwrapped success value.
    """
    return result.unwrap()
