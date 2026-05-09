"""Compiled orchestration artifact models.

Responsibility: define immutable lineage and trigger models shared across compiled plans.
Usage: import from orchestration compilation and adapter contract tests.
Boundary: artifact normalization only; compiled task, plan, and source wrappers live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.sequence import normalize_choice
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str

# ============================================================================
# Types and Constants
# ============================================================================

_TRIGGER_KINDS = ('manual', 'schedule', 'event')

# ============================================================================
# Public API
# ============================================================================


@frozen
class CompiledAssetBinding:
    """Lineage binding for one task input or output."""

    name: str
    key: Tuple[str, ...] = field(factory=tuple)
    kind: str = 'value'

    def __attrs_post_init__(self) -> None:
        """Normalize asset binding fields."""
        object.__setattr__(self, 'name', normalize_non_empty_str(self.name, field='name'))
        object.__setattr__(self, 'key', normalize_str_sequence(self.key, field='key'))
        object.__setattr__(
            self,
            'kind',
            normalize_choice(
                self.kind,
                field='kind',
                allowed=('dataset', 'uri', 'value'),
                missing_message='kind is required',
                invalid_message=("kind must be one of dataset, uri, value (got '{value}')"),
            ),
        )

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic payload."""
        return {
            'name': self.name,
            'key': self.key,
            'kind': self.kind,
        }


@frozen
class CompiledOrchestrationTrigger:
    """Compiled trigger semantics shared across provider projections."""

    kind: str = 'manual'
    schedule: Optional[str] = None
    source: Optional[str] = None
    event: Optional[str] = None
    partition_key: Optional[str] = None
    partition_granularity: Optional[str] = None
    partition_timezone: Optional[str] = None
    backfill_window: Optional[str] = None
    backfill_event_window: Optional[str] = None
    dedup_key: Optional[str] = None
    late_policy: Optional[str] = None
    run_key: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        """Normalize trigger fields."""
        object.__setattr__(
            self,
            'kind',
            normalize_choice(
                self.kind,
                field='kind',
                allowed=_TRIGGER_KINDS,
                missing_message='kind is required',
                invalid_message="kind must be one of manual, schedule, event (got '{value}')",
            ),
        )
        object.__setattr__(
            self,
            'schedule',
            normalize_optional_str(self.schedule, field='schedule'),
        )
        object.__setattr__(self, 'source', normalize_optional_str(self.source, field='source'))
        object.__setattr__(self, 'event', normalize_optional_str(self.event, field='event'))
        object.__setattr__(
            self,
            'partition_key',
            normalize_optional_str(self.partition_key, field='partition_key'),
        )
        object.__setattr__(
            self,
            'partition_granularity',
            normalize_optional_str(
                self.partition_granularity,
                field='partition_granularity',
            ),
        )
        object.__setattr__(
            self,
            'partition_timezone',
            normalize_optional_str(self.partition_timezone, field='partition_timezone'),
        )
        object.__setattr__(
            self,
            'backfill_window',
            normalize_optional_str(self.backfill_window, field='backfill_window'),
        )
        object.__setattr__(
            self,
            'backfill_event_window',
            normalize_optional_str(
                self.backfill_event_window,
                field='backfill_event_window',
            ),
        )
        object.__setattr__(
            self,
            'dedup_key',
            normalize_optional_str(self.dedup_key, field='dedup_key'),
        )
        object.__setattr__(
            self,
            'late_policy',
            normalize_optional_str(self.late_policy, field='late_policy'),
        )
        object.__setattr__(
            self,
            'run_key',
            normalize_optional_str(self.run_key, field='run_key'),
        )

    def to_payload(self) -> Mapping[str, object]:
        """Return a deterministic trigger payload."""
        return {
            'kind': self.kind,
            'schedule': self.schedule,
            'source': self.source,
            'event': self.event,
            'partition_key': self.partition_key,
            'partition_granularity': self.partition_granularity,
            'partition_timezone': self.partition_timezone,
            'backfill_window': self.backfill_window,
            'backfill_event_window': self.backfill_event_window,
            'dedup_key': self.dedup_key,
            'late_policy': self.late_policy,
            'run_key': self.run_key,
        }
