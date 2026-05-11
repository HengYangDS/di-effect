"""Temporal worker execution record helpers.

Responsibility: normalize execution result payloads and aggregate execution reports.
Usage: imported by Temporal governance and worker command execution flows.
Boundary: execution record shaping only; no schedule default resolution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional

from .naming import normalize_job_name

# ============================================================================
# Types and Constants
# ============================================================================

_EXECUTION_CONTEXT_FIELDS = (
    'source',
    'stage',
    'label',
    'profile',
    'job_name',
    'workflow_id',
    'workflow_name',
    'schedule_id',
    'namespace',
    'task_queue',
    'run_id',
    'cycle_stage',
    'verify_mode',
    'cycle_executor_mode',
    'source_status',
    'invocation_trigger',
    'invocation_reason',
)

# ============================================================================
# Public API
# ============================================================================


def normalize_command(command: object) -> List[str]:
    """Normalize one command payload to argv form."""
    if isinstance(command, str):
        token = command.strip()
        return [token] if token else []
    if not isinstance(command, (list, tuple)):
        return []
    rows: List[str] = []
    for item in command:
        token = str(item or '').strip()
        if token:
            rows.append(token)
    return rows


def build_execution_record(
    *,
    command: object,
    exit_code: int,
    started_at: str,
    finished_at: str,
    stdout: object = '',
    stderr: object = '',
    timed_out: bool = False,
    elapsed_seconds: Optional[float] = None,
    timeout_seconds: Optional[int] = None,
    context: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build the canonical Temporal command execution record."""
    normalized_command = normalize_command(command)
    failed = bool(timed_out) or int(exit_code) != 0 or not normalized_command
    record: Dict[str, object] = {
        'status': 'failed' if failed else 'success',
        'judgment': 'failed' if failed else 'success',
        'reason': _execution_reason(
            command=normalized_command,
            exit_code=exit_code,
            timed_out=timed_out,
        ),
        'started_at': str(started_at or '').strip(),
        'finished_at': str(finished_at or '').strip(),
        'exit_code': int(exit_code),
        'command': normalized_command,
        'stdout': str(stdout or ''),
        'stderr': str(stderr or ''),
        'timed_out': bool(timed_out),
    }
    if elapsed_seconds is not None:
        record['elapsed_seconds'] = round(max(0.0, float(elapsed_seconds)), 3)
    if timeout_seconds is not None:
        record['activity_timeout_seconds'] = max(1, int(timeout_seconds))
    _merge_execution_context(record, context)
    return record


def build_execution_report(
    *,
    generated_at: str,
    profile: str,
    fail_fast: bool,
    records: Iterable[Mapping[str, object]],
    source: str = '',
) -> Dict[str, object]:
    """Build a canonical batch execution report from command records."""
    normalized_records = [dict(row) for row in records if isinstance(row, Mapping)]
    failed = [
        row
        for row in normalized_records
        if str(row.get('status') or '').strip().lower() != 'success'
    ]
    payload: Dict[str, object] = {
        'generated_at': str(generated_at or '').strip(),
        'profile': str(profile or '').strip().lower(),
        'status': 'failed' if failed else 'success',
        'judgment': 'failed' if failed else 'success',
        'reason': 'stage_failed' if failed else '',
        'ok': not failed,
        'fail_fast': bool(fail_fast),
        'records': normalized_records,
        'failed': failed,
    }
    source_token = str(source or '').strip()
    if source_token:
        payload['source'] = source_token
    return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _execution_reason(*, command: List[str], exit_code: int, timed_out: bool) -> str:
    """Resolve the canonical execution failure reason."""
    if not command:
        return 'command_missing'
    if timed_out:
        return 'command_timed_out'
    if int(exit_code) != 0:
        return 'command_failed'
    return ''


def _merge_execution_context(
    record: Dict[str, object],
    context: Optional[Mapping[str, object]],
) -> None:
    """Copy whitelisted execution context fields into one record."""
    if not isinstance(context, Mapping):
        return
    for key in _EXECUTION_CONTEXT_FIELDS:
        raw = context.get(key)
        if key == 'job_name':
            job_name = normalize_job_name(raw)
            if not job_name:
                continue
            record['job_name'] = job_name
            record['source_job_name'] = job_name
            continue
        token = str(raw or '').strip()
        if token:
            record[key] = token
