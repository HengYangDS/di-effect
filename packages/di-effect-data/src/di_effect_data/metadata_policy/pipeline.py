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
from di_effect_data.metadata_policy._shared import _require_any_when
from di_effect_data.metadata_policy._shared import _require_positive_int
from di_effect_data.metadata_policy._shared import _require_when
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


def validate_pipeline_semantics(
    metadata: Mapping[str, object],
    strict: bool,
) -> list:
    """Validate pipeline metadata semantics.

    Args:
        metadata (Mapping[str, object]): Pipeline metadata to validate.
        strict (bool): Whether to treat ambiguous semantics as errors.

    Returns:
        list: Validation issues for policy evaluation.
    """
    issues = []
    issues.extend(_validate_trigger_semantics(metadata))
    issues.extend(_validate_backfill_semantics(metadata, strict))
    issues.extend(_validate_lifecycle_semantics(metadata))
    issues.extend(_validate_audit_semantics(metadata, strict))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_trigger_semantics(metadata: Mapping[str, object]) -> list:
    """Validate trigger semantics.

    Args:
        metadata (Mapping[str, object]): Pipeline metadata to inspect.

    Returns:
        list: Validation issues for trigger semantics.
    """
    issues = []
    trigger_type = metadata.get('trigger.type')
    trigger_event = metadata.get('trigger.event')
    _require_when(
        metadata,
        issues,
        key='trigger.source',
        condition=trigger_type == 'event',
        message='trigger.source is required when trigger.type=event',
    )
    _require_when(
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
    """Validate backfill semantics.

    Args:
        metadata (Mapping[str, object]): Pipeline metadata to inspect.
        strict (bool): Whether to treat ambiguous semantics as errors.

    Returns:
        list: Validation issues for backfill semantics.
    """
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
    _require_any_when(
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
    _require_positive_int(
        metadata,
        issues,
        key='backfill.max_runs',
        message='backfill.max_runs must be positive',
    )
    return issues


def _validate_lifecycle_semantics(metadata: Mapping[str, object]) -> list:
    """Validate lifecycle semantics.

    Args:
        metadata (Mapping[str, object]): Pipeline metadata to inspect.

    Returns:
        list: Validation issues for lifecycle semantics.
    """
    issues = []
    _require_positive_int(
        metadata,
        issues,
        key='lifecycle.retention_days',
        message='lifecycle.retention_days must be positive',
    )
    return issues


def _validate_audit_semantics(metadata: Mapping[str, object], strict: bool) -> list:
    """Validate audit envelope semantics for IR consistency.

    Args:
        metadata (Mapping[str, object]): Pipeline metadata to inspect.
        strict (bool): Whether to treat missing audit fields as errors.

    Returns:
        list: Validation issues for audit semantics.
    """
    issues = []
    level = LEVEL_ERROR if strict else LEVEL_WARNING

    # Every pipeline should have an IR hash for audit consistency
    _require_when(
        metadata,
        issues,
        key='pipeline.ir.hash',
        condition=True,
        message='pipeline.ir.hash is required for audit consistency',
        level=level,
    )

    # If it's a query-based pipeline, logical hash is required
    is_query = 'query.sql' in metadata or 'query.logical.hash' in metadata
    _require_when(
        metadata,
        issues,
        key='query.ir.logical.hash',
        condition=is_query,
        message='query.ir.logical.hash is required for query-based pipelines',
        level=level,
    )

    # Engine target must be specified if physical hash is present
    if 'query.ir.physical.hash' in metadata:
        _require_when(
            metadata,
            issues,
            key='engine.target',
            condition=True,
            message='engine.target is required when query.ir.physical.hash is present',
            level=LEVEL_ERROR,
        )

    return issues
