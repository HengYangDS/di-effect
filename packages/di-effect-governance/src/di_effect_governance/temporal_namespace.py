"""Temporal namespace governance policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from typing import Dict
from typing import List

# ============================================================================
# Config
# ============================================================================

CANONICAL_NAMESPACE = 'di-effect'
DEFAULT_NAMESPACE = 'default'
ANSI_ESCAPE_RE = re.compile(r'\x1B\[[0-?]*[ -/]*[@-~]')

# ============================================================================
# Helpers
# ============================================================================


def evaluate_namespace_policy(*, temporal_namespace: str, allow_noncanonical: bool) -> Dict[str, object]:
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
    """Parse schedule IDs from tctl schedule list output."""
    ids: List[str] = []
    for raw_line in str(raw_stdout or '').splitlines():
        line = ANSI_ESCAPE_RE.sub('', raw_line).strip()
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
    """Parse workflow IDs from tctl wf listall --print_json output."""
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
