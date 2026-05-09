"""Temporal namespace governance policy helpers.

Responsibility: Centralize namespace policy parsing for Temporal management command surfaces.
Usage: Import helpers when validating namespaces or parsing Temporal CLI output.
Boundary: Pure parsing and policy logic only; no subprocess or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from typing import Dict
from typing import List
from typing import Mapping
from typing import Tuple
from typing import cast

# ============================================================================
# Types and Constants
# ============================================================================

CANONICAL_NAMESPACE = 'di-effect'
DEFAULT_NAMESPACE = 'default'
_ANSI_ESCAPE_RE = re.compile(r'\x1B\[[0-?]*[ -/]*[@-~]')

# ============================================================================
# Public API
# ============================================================================


def evaluate_namespace_policy(
    *, temporal_namespace: str, allow_noncanonical: bool
) -> Dict[str, object]:
    """Evaluate namespace governance policy for runtime actions."""
    namespace = str(temporal_namespace or '').strip() or CANONICAL_NAMESPACE
    violated = bool(namespace != CANONICAL_NAMESPACE and not bool(allow_noncanonical))
    return {
        'namespace': namespace,
        'canonical_namespace': CANONICAL_NAMESPACE,
        'allow_noncanonical_namespace': bool(allow_noncanonical),
        'violated': violated,
    }


def parse_schedule_list_ids(raw_stdout: str) -> List[str]:
    """Parse schedule IDs from Temporal CLI schedule-list output."""
    text = str(raw_stdout or '').strip()
    if not text:
        return []
    payload = _decode_json(text)
    if payload is not None:
        ids = _collect_temporal_ids(
            payload,
            keys=('scheduleId', 'scheduleID', 'schedule_id', 'id'),
        )
        if ids:
            return ids
    return _parse_schedule_ids_from_table(text)


def parse_open_workflow_ids_json(raw_stdout: str) -> List[str]:
    """Parse workflow IDs from Temporal CLI workflow-list JSON output."""
    text = str(raw_stdout or '').strip()
    if not text:
        return []
    payload = _decode_json(text)
    if payload is None:
        return []
    return _collect_temporal_ids(
        payload,
        keys=('workflowId', 'workflowID', 'workflow_id', 'id'),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _decode_json(text: str) -> object:
    """Decode one JSON payload or return None for non-JSON text."""
    try:
        return json.loads(text)
    except ValueError:
        return None


def _parse_schedule_ids_from_table(text: str) -> List[str]:
    """Parse schedule IDs from Temporal CLI table output."""
    ids: List[str] = []
    for raw_line in text.splitlines():
        token = _schedule_table_token(raw_line)
        if token and token not in ids:
            ids.append(token)
    return ids


def _schedule_table_token(raw_line: str) -> str:
    """Return a schedule ID token from one table row when present."""
    line = _ANSI_ESCAPE_RE.sub('', raw_line).strip()
    if not line:
        return ''
    upper = line.upper()
    if 'SCHEDULE' in upper and 'ID' in upper:
        return ''
    if set(line) <= {'-', '+', '|', ' '}:
        return ''
    if line.startswith('#'):
        return ''
    token = line.split()[0].strip()
    if token.lower() in {'scheduleid', 'id'}:
        return ''
    return token


def _collect_temporal_ids(payload: object, *, keys: Tuple[str, ...]) -> List[str]:
    """Collect Temporal identifiers from nested JSON while preserving order."""
    ids: List[str] = []
    _collect_temporal_ids_into(payload, keys=keys, ids=ids)
    return ids


def _collect_temporal_ids_into(payload: object, *, keys: Tuple[str, ...], ids: List[str]) -> None:
    """Append Temporal identifiers from one nested payload."""
    if isinstance(payload, dict):
        payload_mapping = cast(Mapping[str, object], payload)
        for key in keys:
            value = str(payload_mapping.get(key) or '').strip()
            if value and value not in ids:
                ids.append(value)
        for value in payload_mapping.values():
            _collect_temporal_ids_into(value, keys=keys, ids=ids)
        return
    if isinstance(payload, list):
        for item in payload:
            _collect_temporal_ids_into(item, keys=keys, ids=ids)
