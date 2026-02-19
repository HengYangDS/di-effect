"""Pipeline-level metadata policy semantics.

Responsibility: Validate pipeline metadata to prevent inconsistent trigger/backfill policy states.
Usage: Call during policy evaluation to surface semantic issues early.
Boundary: Does not execute pipeline logic or perform runtime IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping

from di_effect_core.diagnostics.validation import issue
from di_effect_data.metadata_registry.constants import LEVEL_ERROR
from di_effect_data.metadata_registry.constants import LEVEL_WARNING

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'validate_pipeline_semantics',
]

# ============================================================================
# Public API
# ============================================================================


def validate_pipeline_semantics(  # noqa: C901
    metadata: Mapping[str, object],
    strict: bool,
) -> list:
    """Validate pipeline metadata semantics.

    Args:
        metadata: Pipeline metadata to validate.
        strict: Whether to treat ambiguous semantics as errors.

    Returns:
        A list of validation issues for policy evaluation.
    """
    issues = []
    trigger_type = metadata.get('trigger.type')
    trigger_source = metadata.get('trigger.source')
    trigger_event = metadata.get('trigger.event')

    if trigger_type == 'event':
        if not trigger_source:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='trigger.source is required when trigger.type=event',
                    key='trigger.source',
                )
            )
        if not trigger_event:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='trigger.event is required when trigger.type=event',
                    key='trigger.event',
                )
            )
    elif trigger_event:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message='trigger.event requires trigger.type=event',
                key='trigger.event',
            )
        )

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
                message=('backfill.event_window overrides backfill.window when trigger.type=event'),
                key='backfill.event_window',
            )
        )
    if has_backfill and not (backfill_window or backfill_event_window):
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message=(
                    'backfill.window or backfill.event_window is required '
                    'when backfill policies are set'
                ),
                key='backfill.window',
            )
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
    if 'backfill.max_runs' in metadata:
        max_runs = metadata.get('backfill.max_runs')
        if isinstance(max_runs, int) and not isinstance(max_runs, bool) and max_runs <= 0:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='backfill.max_runs must be positive',
                    key='backfill.max_runs',
                )
            )

    if 'lifecycle.retention_days' in metadata:
        retention = metadata.get('lifecycle.retention_days')
        if isinstance(retention, int) and not isinstance(retention, bool) and retention <= 0:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='lifecycle.retention_days must be positive',
                    key='lifecycle.retention_days',
                )
            )

    return issues
