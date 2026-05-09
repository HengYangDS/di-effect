"""Control-plane identity helpers.

Responsibility: Validate and resolve control-plane agent/task identifiers.
Usage: Use get_agent_id() for CLI args/env resolution and validate_task_id() for IDs.
Boundary: Pure helpers; no I/O beyond env lookup.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import List
from typing import Optional

from di_effect_cli.control_plane.core.constants import TASK_ID_RE
from di_effect_core.normalize.tokens.sequences.text import text_tokens

# ============================================================================
# Public API
# ============================================================================


def get_agent_id(args: object) -> Optional[str]:
    """Return the agent id from args or environment."""
    agent = getattr(args, 'agent', None)
    return agent or os.environ.get('AGENT_ID')


def validate_task_id(task_id: str) -> Optional[str]:
    """Validate a task identifier string."""
    if not TASK_ID_RE.match(task_id):
        return 'Invalid task id. Use lowercase letters, digits, dash, or underscore.'
    return None


def normalize_task_ids(value: object, *, strict: bool = False) -> List[str]:
    """Normalize one task-id collection from CLI or event payloads."""
    normalized: List[str] = []
    for token in text_tokens(value, split_commas=True):
        error = validate_task_id(token)
        if error:
            if strict:
                raise ValueError(error)
            continue
        normalized.append(token)
    return normalized


def normalize_context_refs(value: object) -> List[str]:
    """Normalize one context-ref collection from CLI or event payloads."""
    normalized: List[str] = []
    seen = set()
    for item in text_tokens(value, split_commas=True):
        token = item.replace('\\', '/')
        if not token or token in seen:
            continue
        seen.add(token)
        normalized.append(token)
    return normalized
