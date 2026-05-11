"""Temporal runtime-fact helpers.

Responsibility: normalize runtime-fact rows and load runtime-fact JSONL payloads.
Usage: imported by governance reporting and Temporal schedule execution flows.
Boundary: runtime-fact parsing only; no Temporal client or retry policy construction.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_compat.stdlib.datetime import datetime_fromisoformat

from .naming import normalize_job_name
from .scheduling.triggers import build_invocation_context

# ============================================================================
# Public API
# ============================================================================


def build_runtime_fact_record(
    *,
    payload: Mapping[str, object],
    result: Optional[Mapping[str, object]] = None,
    workflow_id: str = '',
    run_id: str = '',
    workflow_status: str = '',
) -> Dict[str, object]:
    """Build one runtime fact row from schedule payload and execution result."""
    result_mapping = dict(result or {})
    payload_mapping = dict(payload or {})
    normalized_job = normalize_job_name(payload_mapping.get('job_name'))
    resolved_workflow_id = str(
        workflow_id or payload_mapping.get('workflow_id') or result_mapping.get('workflow_id') or ''
    ).strip()
    resolved_run_id = str(
        run_id or payload_mapping.get('run_id') or result_mapping.get('run_id') or ''
    ).strip()
    runtime_fact_submitted_at = str(
        result_mapping.get('started_at')
        or result_mapping.get('finished_at')
        or payload_mapping.get('runtime_fact_submitted_at')
        or payload_mapping.get('submitted_at')
        or ''
    ).strip()
    runtime_fact_submitted = bool(resolved_workflow_id and runtime_fact_submitted_at)
    runtime_fact_reason = ''
    if not runtime_fact_submitted:
        runtime_fact_reason = 'workflow_id_missing'
    resolved_workflow_status = str(
        workflow_status or result_mapping.get('workflow_status') or ''
    ).strip()
    source_status = str(payload_mapping.get('source_status') or 'scheduled_execution').strip()
    resolved_invocation_context = build_invocation_context(
        invocation_trigger=result_mapping.get('invocation_trigger')
        or payload_mapping.get('invocation_trigger')
        or ('periodic' if source_status == 'scheduled_execution' else 'manual'),
        invocation_reason=result_mapping.get('invocation_reason')
        or payload_mapping.get('invocation_reason')
        or '',
    )
    return {
        'job_name': normalized_job,
        'source_job_name': normalized_job,
        'schedule_id': str(payload_mapping.get('schedule_id') or '').strip(),
        'workflow_name': str(payload_mapping.get('workflow_name') or '').strip(),
        'workflow_id': resolved_workflow_id,
        'run_id': resolved_run_id,
        'namespace': str(payload_mapping.get('namespace') or '').strip(),
        'task_queue': str(payload_mapping.get('task_queue') or '').strip(),
        'profile': str(payload_mapping.get('profile') or '').strip().lower(),
        'cycle_stage': str(payload_mapping.get('cycle_stage') or '').strip().lower(),
        'verify_mode': str(payload_mapping.get('verify_mode') or '').strip().lower(),
        'cycle_executor_mode': str(payload_mapping.get('cycle_executor_mode') or '')
        .strip()
        .lower(),
        'source_status': source_status,
        'invocation_trigger': resolved_invocation_context['invocation_trigger'],
        'invocation_reason': resolved_invocation_context['invocation_reason'],
        'started_at': str(result_mapping.get('started_at') or '').strip(),
        'finished_at': str(result_mapping.get('finished_at') or '').strip(),
        'status': str(result_mapping.get('status') or '').strip(),
        'reason': str(result_mapping.get('reason') or '').strip(),
        'exit_code': _int_or_zero(result_mapping.get('exit_code')),
        'runtime_fact_submitted': runtime_fact_submitted,
        'runtime_fact_reason': runtime_fact_reason,
        'runtime_fact_submitted_at': runtime_fact_submitted_at,
        'workflow_status': resolved_workflow_status,
    }


def load_runtime_fact_rows(
    *,
    path: Path,
    max_rows: int,
    read_lines_fn: Callable[..., Iterable[str]],
) -> List[Dict[str, object]]:
    """Load runtime fact JSONL rows with one shared contract parser."""
    if not path.exists():
        return []
    rows: List[Dict[str, object]] = []
    try:
        for line in read_lines_fn(path, encoding='utf-8'):
            payload = _parse_json_mapping(line)
            if payload:
                rows.append(payload)
    except OSError:
        return []
    if len(rows) <= int(max_rows):
        return rows
    return rows[-int(max_rows) :]


def normalize_runtime_fact_row(row: object) -> Dict[str, object]:
    """Normalize one runtime fact row into canonical Temporal runtime fact fields."""
    payload = dict(row) if isinstance(row, Mapping) else {}
    if _is_temporal_chronicle_execution_row(payload):
        return _normalize_temporal_chronicle_fact_row(payload)
    runtime_fact = payload.get('runtime_fact')
    runtime_fact_payload = dict(runtime_fact) if isinstance(runtime_fact, Mapping) else {}
    workflow_id = str(
        payload.get('workflow_id') or runtime_fact_payload.get('workflow_id') or ''
    ).strip()
    workflow_status = str(
        payload.get('workflow_status') or runtime_fact_payload.get('workflow_status') or ''
    ).strip()
    submitted_at = str(
        payload.get('runtime_fact_submitted_at')
        or runtime_fact_payload.get('submitted_at')
        or payload.get('submitted_at')
        or ''
    ).strip()
    runtime_fact_value = payload.get('runtime_fact_submitted')
    if runtime_fact_value in (None, ''):
        runtime_fact_value = runtime_fact_payload.get('submitted')
    submitted = _runtime_fact_submitted(
        runtime_fact_value=runtime_fact_value,
        workflow_id=workflow_id,
        submitted_at=submitted_at,
    )
    reason = str(
        payload.get('runtime_fact_reason')
        or runtime_fact_payload.get('reason')
        or payload.get('reason')
        or ('unknown' if not submitted and payload else '')
    ).strip()
    job_name = normalize_job_name(
        payload.get('source_job_name')
        or payload.get('job_name')
        or payload.get('source_job')
        or payload.get('name')
        or runtime_fact_payload.get('job_name')
    )
    source_status = str(payload.get('source_status') or '').strip()
    resolved_invocation_context = build_invocation_context(
        invocation_trigger=payload.get('invocation_trigger')
        or runtime_fact_payload.get('invocation_trigger')
        or ('periodic' if source_status == 'scheduled_execution' else 'manual'),
        invocation_reason=payload.get('invocation_reason')
        or runtime_fact_payload.get('invocation_reason')
        or '',
    )
    return {
        'submitted': submitted,
        'reason': reason if not submitted else '',
        'workflow_id': workflow_id,
        'workflow_status': workflow_status,
        'job_name': job_name,
        'source_job_name': job_name,
        'source_status': source_status,
        'invocation_trigger': resolved_invocation_context['invocation_trigger'],
        'invocation_reason': resolved_invocation_context['invocation_reason'],
        'submitted_at': submitted_at,
    }


def runtime_fact_row_timestamp(row: object) -> Optional[datetime]:
    """Return the best UTC timestamp available from one runtime fact row."""
    payload = dict(row) if isinstance(row, Mapping) else {}
    normalized = normalize_runtime_fact_row(payload)
    candidates = (
        payload.get('finished_at'),
        payload.get('started_at'),
        normalized.get('submitted_at'),
        payload.get('recorded_at_utc'),
        payload.get('generated_at_utc'),
        payload.get('generated_at'),
        payload.get('created_at'),
    )
    for raw in candidates:
        parsed = _parse_utc_timestamp(raw)
        if parsed is not None:
            return parsed
    return None


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_json_mapping(raw: object) -> Dict[str, object]:
    """Parse one JSON text line into a mapping when possible."""
    text = str(raw or '').strip()
    if not text:
        return {}
    try:
        payload = json.loads(text)
    except ValueError:
        return {}
    return dict(payload) if isinstance(payload, Mapping) else {}


def _runtime_fact_submitted(
    *,
    runtime_fact_value: object,
    workflow_id: str,
    submitted_at: str,
) -> bool:
    """Resolve whether one row represents a submitted runtime fact."""
    if isinstance(runtime_fact_value, bool):
        return runtime_fact_value
    token = str(runtime_fact_value or '').strip().lower()
    if token in {'1', 'true', 'yes', 'on'}:
        return True
    if token in {'0', 'false', 'no', 'off'}:
        return False
    return bool(workflow_id) and bool(str(submitted_at).strip())


def _int_or_zero(value: object) -> int:
    """Return one dynamic value as an integer, defaulting invalid values to zero."""
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float, str, bytes, bytearray)):
        try:
            return int(value)
        except (TypeError, ValueError):
            return 0
    return 0


def _is_temporal_chronicle_execution_row(payload: Mapping[str, object]) -> bool:
    """Return whether one row is a Temporal execution chronicle event."""
    if str(payload.get('type') or '').strip() != 'kernel.chronicle':
        return False
    if str(payload.get('entry_kind') or '').strip() != 'run':
        return False
    runtime = str(payload.get('runtime') or '').strip()
    if runtime:
        return runtime == 'temporal'
    nested_payload = payload.get('payload')
    if not isinstance(nested_payload, Mapping):
        return False
    nested_mapping = cast(Mapping[str, object], nested_payload)
    return str(nested_mapping.get('runtime') or '').strip() == 'temporal'


def _normalize_temporal_chronicle_fact_row(
    payload: Mapping[str, object],
) -> Dict[str, object]:
    """Normalize one Temporal chronicle run event into runtime fact shape."""
    nested_payload = payload.get('payload')
    payload_mapping = dict(nested_payload) if isinstance(nested_payload, Mapping) else {}
    runtime_fact = payload_mapping.get('runtime_fact')
    runtime_fact_payload = dict(runtime_fact) if isinstance(runtime_fact, Mapping) else {}
    workflow_id = str(
        payload.get('workflow_id') or payload_mapping.get('workflow_id') or ''
    ).strip()
    workflow_status = str(
        payload.get('workflow_status')
        or payload_mapping.get('workflow_status')
        or runtime_fact_payload.get('workflow_status')
        or ''
    ).strip()
    submitted_at = str(
        payload.get('runtime_fact_submitted_at')
        or payload_mapping.get('runtime_fact_submitted_at')
        or runtime_fact_payload.get('submitted_at')
        or payload_mapping.get('submitted_at')
        or ''
    ).strip()
    runtime_fact_value = payload.get('runtime_fact_submitted')
    if runtime_fact_value in (None, ''):
        runtime_fact_value = payload_mapping.get('runtime_fact_submitted')
    if runtime_fact_value in (None, ''):
        runtime_fact_value = runtime_fact_payload.get('submitted')
    submitted = _runtime_fact_submitted(
        runtime_fact_value=runtime_fact_value,
        workflow_id=workflow_id,
        submitted_at=submitted_at,
    )
    runtime_fact_reason = str(
        payload.get('runtime_fact_reason')
        or payload_mapping.get('runtime_fact_reason')
        or runtime_fact_payload.get('reason')
        or ''
    ).strip()
    job_name = normalize_job_name(
        payload.get('job_name')
        or payload_mapping.get('job_name')
        or payload.get('source_job_name')
        or payload_mapping.get('source_job_name')
    )
    source_status = str(
        payload.get('source_status') or payload_mapping.get('source_status') or ''
    ).strip()
    resolved_invocation_context = build_invocation_context(
        invocation_trigger=payload.get('invocation_trigger')
        or payload_mapping.get('invocation_trigger')
        or runtime_fact_payload.get('invocation_trigger')
        or ('periodic' if source_status == 'scheduled_execution' else 'manual'),
        invocation_reason=payload.get('invocation_reason')
        or payload_mapping.get('invocation_reason')
        or runtime_fact_payload.get('invocation_reason')
        or '',
    )
    return {
        'submitted': submitted,
        'reason': runtime_fact_reason if not submitted else '',
        'workflow_id': workflow_id,
        'workflow_status': workflow_status,
        'job_name': job_name,
        'source_job_name': job_name,
        'source_status': source_status,
        'invocation_trigger': resolved_invocation_context['invocation_trigger'],
        'invocation_reason': resolved_invocation_context['invocation_reason'],
        'submitted_at': submitted_at,
    }


def _parse_utc_timestamp(raw: object) -> Optional[datetime]:
    """Parse an ISO8601 timestamp into aware UTC datetime."""
    value = str(raw or '').strip()
    if not value:
        return None
    try:
        if value.endswith('Z'):
            return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
        parsed = datetime_fromisoformat(value)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None
