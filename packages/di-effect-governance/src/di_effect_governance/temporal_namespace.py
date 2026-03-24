"""Temporal namespace governance policy helpers.

Responsibility: Centralize namespace policy parsing for Temporal management scripts.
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

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CANONICAL_NAMESPACE',
    'DEFAULT_NAMESPACE',
    'evaluate_namespace_policy',
    'parse_open_workflow_ids_json',
    'parse_schedule_list_ids',
]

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
    """Evaluate namespace governance policy for runtime actions.

    Args:
        temporal_namespace (str): Requested Temporal namespace value.
        allow_noncanonical (bool): Whether non-canonical namespaces are allowed.

    Returns:
        Dict[str, object]: Normalized namespace policy payload.
    """
    namespace = str(temporal_namespace or '').strip() or CANONICAL_NAMESPACE
    violated = bool(namespace != CANONICAL_NAMESPACE and not bool(allow_noncanonical))
    return {
        'namespace': namespace,
        'canonical_namespace': CANONICAL_NAMESPACE,
        'allow_noncanonical_namespace': bool(allow_noncanonical),
        'violated': violated,
    }


def parse_schedule_list_ids(raw_stdout: str) -> List[str]:
    """Parse schedule IDs from ``tctl schedule list`` output.

    Args:
        raw_stdout (str): Raw CLI stdout payload.

    Returns:
        List[str]: Stable ordered schedule IDs.
    """
    ids: List[str] = []
    for raw_line in str(raw_stdout or '').splitlines():
        line = _ANSI_ESCAPE_RE.sub('', raw_line).strip()
        if not line:
            continue
        upper = line.upper()
        if 'SCHEDULE' in upper and 'ID' in upper:
            continue
        if set(line) <= {'-', '+', '|', ' '}:
            continue
        if line.startswith('#'):
            continue
        token = line.split()[0].strip()
        if not token:
            continue
        lower = token.lower()
        if lower in {'scheduleid', 'id'}:
            continue
        if token not in ids:
            ids.append(token)
    return ids


def parse_open_workflow_ids_json(raw_stdout: str) -> List[str]:
    """Parse workflow IDs from JSON ``tctl wf listall`` output.

    Args:
        raw_stdout (str): Raw CLI stdout payload.

    Returns:
        List[str]: Stable ordered workflow IDs.
    """
    text = str(raw_stdout or '').strip()
    if not text:
        return []
    try:
        payload = json.loads(text)
    except ValueError:
        return []
    if not isinstance(payload, list):
        return []
    ids: List[str] = []
    for row in payload:
        if not isinstance(row, dict):
            continue
        execution = row.get('execution')
        if not isinstance(execution, dict):
            continue
        workflow_id = str(execution.get('workflowId') or '').strip()
        if workflow_id and workflow_id not in ids:
            ids.append(workflow_id)
    return ids
