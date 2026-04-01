"""Skill-discovery input health helpers.

Responsibility: Normalize discovery timestamps, load assumptions, and classify repo-local input health for operator-facing diagnostics.
Usage: Call from local-first discovery/report flows to inspect assumptions and input freshness.
Boundary: Repo-local filesystem reads only; no path-resolution strategy.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.workflow.telemetry import parse_utc_timestamp

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'collect_input_health',
    'count_recent_event_rows',
    'event_timestamp',
    'load_assumptions',
    'summarize_input_health',
]

# ============================================================================
# Public API
# ============================================================================

_EVENT_TIMESTAMP_FIELDS = (
    'ts',
    'timestamp',
    'finished_at',
    'started_at',
    'generated_at',
    'created_at',
    'updated_at',
)
_INPUT_HEALTH_BLOCKING_KEYS = ('events_log',)
_INPUT_HEALTH_ADVISORY_STATUSES = {
    'assumptions_root': {'empty', 'stale'},
}


def load_assumptions(
    evidence_root: Path,
    *,
    cutoff: Optional[datetime] = None,
) -> List[Dict[str, object]]:
    """Load assumption rows and optionally filter them to one discovery window.

    Args:
        evidence_root (Path): Assumptions root.
        cutoff (Optional[datetime]): Oldest acceptable timestamp.

    Returns:
        List[Dict[str, object]]: Loaded assumption rows.
    """
    if not evidence_root.exists():
        return []
    rows: List[Dict[str, object]] = []
    for path in sorted(evidence_root.glob('**/assumptions.json')):
        file_mtime = _path_mtime_utc(path)
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
        except ValueError:
            continue
        if not isinstance(payload, list):
            continue
        for item in payload:
            if not isinstance(item, dict):
                continue
            if cutoff is not None:
                item_ts = _assumption_timestamp(item, fallback=file_mtime)
                if item_ts is not None and item_ts < cutoff:
                    continue
            rows.append(item)
    return rows


def event_timestamp(row: Dict[str, object]) -> Optional[datetime]:
    """Resolve event timestamps across control-plane and autonomy schemas.

    Args:
        row (Dict[str, object]): Event row payload.

    Returns:
        Optional[datetime]: Parsed UTC timestamp, or `None`.
    """
    for key in _EVENT_TIMESTAMP_FIELDS:
        parsed = _coerce_timestamp(row.get(key))
        if parsed is not None:
            return parsed
    payload = row.get('payload')
    if isinstance(payload, dict):
        for key in _EVENT_TIMESTAMP_FIELDS:
            parsed = _coerce_timestamp(payload.get(key))
            if parsed is not None:
                return parsed
    return None


def count_recent_event_rows(rows: List[Dict[str, object]], cutoff: datetime) -> int:
    """Count event rows considered inside the active discovery window.

    Args:
        rows (List[Dict[str, object]]): Candidate event rows.
        cutoff (datetime): Discovery-window cutoff.

    Returns:
        int: In-window event count.
    """
    count = 0
    for row in rows:
        ts = event_timestamp(row)
        if ts is not None and ts < cutoff:
            continue
        count += 1
    return count


def collect_input_health(
    *,
    evidence_root: Path,
    events_resolution: Dict[str, object],
    assumptions_resolution: Dict[str, object],
    tests_summary_resolution: Dict[str, object],
    coverage_xml_resolution: Dict[str, object],
    sync_task_report_path: Path,
    cutoff: datetime,
) -> Dict[str, Dict[str, object]]:
    """Collect compact health metadata for discovery inputs.

    Args:
        evidence_root (Path): Resolved assumptions root.
        events_resolution (Dict[str, object]): Events resolution payload.
        assumptions_resolution (Dict[str, object]): Assumptions resolution payload.
        tests_summary_resolution (Dict[str, object]): Tests summary resolution payload.
        coverage_xml_resolution (Dict[str, object]): Coverage XML resolution payload.
        sync_task_report_path (Path): Skill sync report path.
        cutoff (datetime): Discovery-window cutoff.

    Returns:
        Dict[str, Dict[str, object]]: Input-health map.
    """
    return {
        'events_log': _describe_path_health(
            path=Path(str(events_resolution.get('path') or '')),
            cutoff=cutoff,
            configured_path=Path(str(events_resolution.get('configured_path') or '')),
            source=str(events_resolution.get('source') or 'configured'),
        ),
        'assumptions_root': _describe_assumption_health(
            evidence_root=evidence_root,
            cutoff=cutoff,
            configured_path=Path(str(assumptions_resolution.get('configured_path') or '')),
            source=str(assumptions_resolution.get('source') or 'configured'),
        ),
        'tests_summary': _describe_path_health(
            path=Path(str(tests_summary_resolution.get('path') or '')),
            cutoff=cutoff,
            configured_path=Path(str(tests_summary_resolution.get('configured_path') or '')),
            source=str(tests_summary_resolution.get('source') or 'configured'),
        ),
        'coverage_xml': _describe_path_health(
            path=Path(str(coverage_xml_resolution.get('path') or '')),
            cutoff=cutoff,
            configured_path=Path(str(coverage_xml_resolution.get('configured_path') or '')),
            source=str(coverage_xml_resolution.get('source') or 'configured'),
        ),
        'sync_task_report': _describe_path_health(path=sync_task_report_path, cutoff=cutoff),
    }


def summarize_input_health(input_health: object) -> Dict[str, object]:
    """Classify input health into blocking, warning, and advisory gaps.

    Args:
        input_health (object): Raw input-health mapping.

    Returns:
        Dict[str, object]: Health summary buckets.
    """
    if not isinstance(input_health, dict):
        return {
            'inputs_status': 'healthy',
            'degraded_inputs': [],
            'blocking_inputs': [],
            'warning_inputs': [],
            'advisory_inputs': [],
        }
    degraded: List[str] = []
    advisory: List[str] = []
    for name in (
        'events_log',
        'assumptions_root',
        'tests_summary',
        'coverage_xml',
        'sync_task_report',
    ):
        state = input_health.get(name)
        if not isinstance(state, dict):
            continue
        status = str(state.get('status') or '').strip().lower()
        if status and status != 'recent':
            degraded.append(name)
            if _is_advisory_input_health_issue(name=name, status=status):
                advisory.append(name)
    blocking = [name for name in degraded if name in _INPUT_HEALTH_BLOCKING_KEYS]
    warning = [
        name
        for name in degraded
        if name not in _INPUT_HEALTH_BLOCKING_KEYS and name not in advisory
    ]
    inputs_status = 'healthy'
    if blocking:
        inputs_status = 'degraded'
    elif warning:
        inputs_status = 'warning'
    return {
        'inputs_status': inputs_status,
        'degraded_inputs': degraded,
        'blocking_inputs': blocking,
        'warning_inputs': warning,
        'advisory_inputs': advisory,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _path_mtime_utc(path: Path) -> datetime:
    """Return one path mtime as an aware UTC datetime.

    Args:
        path (Path): Target path.

    Returns:
        datetime: UTC modification timestamp.
    """
    return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)


def _assumption_timestamp(
    item: Dict[str, object],
    *,
    fallback: Optional[datetime] = None,
) -> Optional[datetime]:
    """Resolve one assumption record timestamp with producer-friendly fallbacks.

    Args:
        item (Dict[str, object]): Assumption row.
        fallback (Optional[datetime]): Fallback timestamp.

    Returns:
        Optional[datetime]: Parsed timestamp, or fallback.
    """
    for key in (
        'ts',
        'timestamp',
        'generated_at',
        'observed_at',
        'created_at',
        'updated_at',
    ):
        parsed = _coerce_timestamp(item.get(key))
        if parsed is not None:
            return parsed
    item_id = str(item.get('id') or '').strip()
    if item_id and '-auto-' in item_id:
        prefix, _sep, _suffix = item_id.partition('-auto-')
        parsed = parse_utc_timestamp(prefix)
        if parsed is not None:
            return parsed
    return fallback


def _coerce_timestamp(raw: object) -> Optional[datetime]:
    """Coerce one timestamp-like value into aware UTC datetime.

    Args:
        raw (object): Raw timestamp value.

    Returns:
        Optional[datetime]: Parsed timestamp, or `None`.
    """
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        try:
            return datetime.fromtimestamp(float(raw), tz=timezone.utc)
        except (OSError, OverflowError, ValueError):
            return None
    return parse_utc_timestamp(str(raw))


def _describe_path_health(
    *,
    path: Path,
    cutoff: datetime,
    configured_path: Optional[Path] = None,
    source: str = 'configured',
) -> Dict[str, object]:
    """Describe one file-based input source for diagnostics.

    Args:
        path (Path): Resolved path.
        cutoff (datetime): Discovery-window cutoff.
        configured_path (Optional[Path]): Configured path.
        source (str): Resolution source.

    Returns:
        Dict[str, object]: Health summary.
    """
    if not path.exists():
        return {
            'path': str(path),
            'configured_path': str(configured_path or path),
            'resolution_source': source,
            'fallback_used': source != 'configured' or path != (configured_path or path),
            'exists': False,
            'status': 'missing',
            'last_modified_at': '',
        }
    modified_at = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    return {
        'path': str(path),
        'configured_path': str(configured_path or path),
        'resolution_source': source,
        'fallback_used': source != 'configured' or path != (configured_path or path),
        'exists': True,
        'status': 'recent' if modified_at >= cutoff else 'stale',
        'last_modified_at': _format_utc_timestamp(modified_at),
    }


def _describe_assumption_health(
    *,
    evidence_root: Path,
    cutoff: datetime,
    configured_path: Optional[Path] = None,
    source: str = 'configured',
) -> Dict[str, object]:
    """Describe assumptions evidence availability for diagnostics.

    Args:
        evidence_root (Path): Resolved assumptions root.
        cutoff (datetime): Discovery-window cutoff.
        configured_path (Optional[Path]): Configured assumptions path.
        source (str): Resolution source.

    Returns:
        Dict[str, object]: Health summary.
    """
    if not evidence_root.exists():
        return {
            'path': str(evidence_root),
            'configured_path': str(configured_path or evidence_root),
            'resolution_source': source,
            'fallback_used': source != 'configured'
            or evidence_root != (configured_path or evidence_root),
            'exists': False,
            'status': 'missing',
            'last_modified_at': '',
            'files_total': 0,
            'files_in_window': 0,
        }
    assumption_paths = sorted(evidence_root.glob('**/assumptions.json'))
    if not assumption_paths:
        return {
            'path': str(evidence_root),
            'configured_path': str(configured_path or evidence_root),
            'resolution_source': source,
            'fallback_used': source != 'configured'
            or evidence_root != (configured_path or evidence_root),
            'exists': True,
            'status': 'empty',
            'last_modified_at': _format_utc_timestamp(_path_mtime_utc(evidence_root)),
            'files_total': 0,
            'files_in_window': 0,
        }
    latest_modified_at: Optional[datetime] = None
    files_in_window = 0
    for path in assumption_paths:
        modified_at = _path_mtime_utc(path)
        if latest_modified_at is None or modified_at > latest_modified_at:
            latest_modified_at = modified_at
        if modified_at >= cutoff:
            files_in_window += 1
    status = 'recent' if files_in_window else 'stale'
    return {
        'path': str(evidence_root),
        'configured_path': str(configured_path or evidence_root),
        'resolution_source': source,
        'fallback_used': source != 'configured'
        or evidence_root != (configured_path or evidence_root),
        'exists': True,
        'status': status,
        'last_modified_at': _format_utc_timestamp(latest_modified_at),
        'files_total': len(assumption_paths),
        'files_in_window': files_in_window,
    }


def _format_utc_timestamp(value: Optional[datetime]) -> str:
    """Format one UTC timestamp for diagnostics output.

    Args:
        value (Optional[datetime]): Timestamp value.

    Returns:
        str: Formatted UTC timestamp.
    """
    if value is None:
        return ''
    return value.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _is_advisory_input_health_issue(*, name: str, status: str) -> bool:
    """Return whether one non-recent input should be treated as advisory only.

    Args:
        name (str): Input name.
        status (str): Input status token.

    Returns:
        bool: `True` when the degraded input is advisory only.
    """
    token = str(name or '').strip().lower()
    state = str(status or '').strip().lower()
    advisory_states = _INPUT_HEALTH_ADVISORY_STATUSES.get(token) or set()
    return state in advisory_states
