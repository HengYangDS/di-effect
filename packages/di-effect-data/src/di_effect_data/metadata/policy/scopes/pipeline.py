"""Pipeline-level metadata policy semantics.

Responsibility: Validate pipeline metadata to prevent inconsistent trigger/backfill policy states.
Usage: Call during policy evaluation to surface semantic issues early.
Boundary: Does not execute pipeline logic or perform runtime IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_core.diagnostics.validation import issue
from di_effect_data.metadata.policy.requirements import require_any_when
from di_effect_data.metadata.policy.requirements import require_positive_int
from di_effect_data.metadata.policy.requirements import require_when
from di_effect_data.metadata.validation.issue_levels import LEVEL_ERROR
from di_effect_data.metadata.validation.issue_levels import LEVEL_WARNING

# ============================================================================
# Public API
# ============================================================================


def validate_pipeline_semantics(
    metadata: Mapping[str, object],
    strict: bool,
) -> list:
    """Validate pipeline metadata semantics."""
    issues = []
    issues.extend(_validate_trigger_semantics(metadata))
    issues.extend(_validate_backfill_semantics(metadata, strict))
    issues.extend(_validate_lifecycle_semantics(metadata))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_trigger_semantics(metadata: Mapping[str, object]) -> list:
    """Validate trigger semantics."""
    issues = []
    trigger_type = metadata.get('trigger.type')
    trigger_event = metadata.get('trigger.event')
    require_when(
        metadata,
        issues,
        key='trigger.source',
        condition=trigger_type == 'event',
        message='trigger.source is required when trigger.type=event',
    )
    require_when(
        metadata,
        issues,
        key='trigger.event',
        condition=trigger_type == 'event',
        message='trigger.event is required when trigger.type=event',
    )
    if trigger_event and trigger_type != 'event':
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='trigger.event requires trigger.type=event',
                key='trigger.event',
            )
        )
    return issues


def _validate_backfill_semantics(metadata: Mapping[str, object], strict: bool) -> list:
    """Validate backfill semantics."""
    issues = []
    trigger_type = metadata.get('trigger.type')
    backfill_keys = (
        'backfill.max_runs',
        'backfill.dedup_key',
        'backfill.late_policy',
    )
    has_backfill = any(key in metadata for key in backfill_keys)
    backfill_window = metadata.get('backfill.window')
    backfill_event_window = metadata.get('backfill.event_window')
    if trigger_type == 'event' and backfill_window and backfill_event_window:
        level = LEVEL_ERROR if strict else LEVEL_WARNING
        issues.append(
            issue(
                level=level,
                message='backfill.event_window overrides backfill.window when trigger.type=event',
                key='backfill.event_window',
            )
        )
    require_any_when(
        metadata,
        issues,
        keys=('backfill.window', 'backfill.event_window'),
        condition=has_backfill,
        message=(
            'backfill.window or backfill.event_window is required when backfill policies are set'
        ),
        issue_key='backfill.window',
    )
    if backfill_event_window and trigger_type != 'event':
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='backfill.event_window requires trigger.type=event',
                key='backfill.event_window',
            )
        )
    if metadata.get('backfill.dedup_key') and not backfill_event_window:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='backfill.dedup_key requires backfill.event_window',
                key='backfill.dedup_key',
            )
        )
    require_positive_int(
        metadata,
        issues,
        key='backfill.max_runs',
        message='backfill.max_runs must be positive',
    )
    return issues


def _validate_lifecycle_semantics(metadata: Mapping[str, object]) -> list:
    """Validate lifecycle semantics."""
    issues = []
    require_positive_int(
        metadata,
        issues,
        key='lifecycle.retention_days',
        message='lifecycle.retention_days must be positive',
    )
    return issues
