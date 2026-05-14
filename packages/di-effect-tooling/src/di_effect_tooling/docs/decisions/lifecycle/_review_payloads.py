"""Machine payload builders for decision-record review reports.

Responsibility: build JSON-compatible payloads for staleness, drift, and spot-check reports.
Usage: imported by ``review_reports`` command handlers before optional JSON report writing.
Boundary: payload projection only; command execution and terminal rendering stay in review reports.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from typing import Any
from typing import Dict
from typing import Sequence
from typing import Tuple

# ============================================================================
# Public API
# ============================================================================


def staleness_json_payload(
    today_value: date,
    review_window_days: int,
    records: Sequence[object],
    stale_records: Sequence[Tuple[str, object]],
    archived_refs: Sequence[str],
    missing_refs: Sequence[str],
    findings: Sequence[str],
) -> Dict[str, object]:
    """Return the schema-versioned staleness report payload."""
    return {
        'schema_version': 1,
        'report_type': 'decision_staleness_report',
        'status': 'blocked' if findings else 'ready',
        'report_date': today_value.isoformat(),
        'review_window_days': review_window_days,
        'primary_records': len(records),
        'stale_records': [
            {'record_id': record_id, 'reason': str(reason)} for record_id, reason in stale_records
        ],
        'archived_openspec_references': list(archived_refs),
        'missing_path_references': list(missing_refs),
        'findings': list(findings),
    }


def drift_json_payload(
    base_ref: object,
    head_ref: object,
    changed_paths: Sequence[str],
    matches: Sequence[Any],
    findings: Sequence[str],
    *,
    failed: bool,
) -> Dict[str, object]:
    """Return the schema-versioned drift report payload."""
    return {
        'schema_version': 1,
        'report_type': 'decision_drift_report',
        'status': 'blocked' if failed else 'ready',
        'base_ref': str(base_ref or 'working tree'),
        'head_ref': str(head_ref or 'working tree'),
        'changed_paths': list(changed_paths),
        'governed_changed_paths': sorted({str(item.path) for item in matches}),
        'impacted_records': sorted({str(item.record_id) for item in matches}),
        'review_candidates': [
            {
                'path': item.path,
                'record_id': item.record_id,
                'edge_type': item.edge_type,
                'target': item.target,
                'recommendation': item.recommendation,
            }
            for item in matches
        ],
        'findings': list(findings),
    }


def spot_check_json_payload(
    requested: Sequence[str],
    rows: Sequence[Tuple[str, str]],
    findings: Sequence[str],
) -> Dict[str, object]:
    """Return the schema-versioned spot-check report payload."""
    return {
        'schema_version': 1,
        'report_type': 'decision_spot_check_report',
        'status': 'blocked' if findings else 'ready',
        'requested_records': list(requested),
        'checked_records': [
            {'record_id': record_id, 'review': review} for record_id, review in rows
        ],
        'findings': list(findings),
    }
