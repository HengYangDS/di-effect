"""Control-plane identity helpers.

Responsibility: Validate and resolve control-plane agent/task identifiers.
Usage: Use get_agent_id() for CLI args/env resolution and validate_task_id() for IDs.
Boundary: Pure helpers; no I/O beyond env lookup.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Any
from typing import List
from typing import Optional

from di_effect_cli.agents.core.constants import TASK_ID_RE

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'get_agent_id',
    'normalize_context_refs',
    'normalize_task_ids',
    'validate_task_id',
]

# ============================================================================
# Public API
# ============================================================================


def get_agent_id(args: Any) -> Optional[str]:
    """Return the agent id from args or environment.

    Args:
        args (Any): Parsed CLI arguments with an agent attribute.

    Returns:
        Optional[str]: Agent id when available.
    """
    agent = getattr(args, 'agent', None)
    return agent or os.environ.get('AGENT_ID')


def validate_task_id(task_id: str) -> Optional[str]:
    """Validate a task identifier string.

    Args:
        task_id (str): Task id to validate.

    Returns:
        Optional[str]: Error message when invalid, otherwise None.
    """
    if not TASK_ID_RE.match(task_id):
        return 'Invalid task id. Use lowercase letters, digits, dash, or underscore.'
    return None


def normalize_task_ids(value: Any, *, strict: bool = False) -> List[str]:
    """Normalize one task-id collection from CLI or event payloads.

    Args:
        value (Any): Candidate task-id collection. Accepts a comma string or iterable.
        strict (bool): Whether invalid ids should raise instead of being skipped.

    Returns:
        List[str]: Unique normalized task ids preserving first-seen order.

    Raises:
        ValueError: When ``strict`` is true and an invalid task id is present.
    """
    raw_items: List[Any]
    if value is None:
        raw_items = []
    elif isinstance(value, str):
        raw_items = value.split(',')
    elif isinstance(value, (list, tuple, set)):
        raw_items = list(value)
    else:
        raw_items = [value]
    normalized: List[str] = []
    seen = set()
    for item in raw_items:
        token = str(item or '').strip()
        if not token or token in seen:
            continue
        error = validate_task_id(token)
        if error:
            if strict:
                raise ValueError(error)
            continue
        seen.add(token)
        normalized.append(token)
    return normalized


def normalize_context_refs(value: Any) -> List[str]:
    """Normalize one context-ref collection from CLI or event payloads.

    Args:
        value (Any): Candidate context-ref collection. Accepts a comma string or iterable.

    Returns:
        List[str]: Unique normalized refs preserving first-seen order.
    """
    raw_items: List[Any]
    if value is None:
        raw_items = []
    elif isinstance(value, str):
        raw_items = value.split(',')
    elif isinstance(value, (list, tuple, set)):
        raw_items = list(value)
    else:
        raw_items = [value]
    normalized: List[str] = []
    seen = set()
    for item in raw_items:
        token = str(item or '').strip().replace('\\', '/')
        if not token or token in seen:
            continue
        seen.add(token)
        normalized.append(token)
    return normalized
