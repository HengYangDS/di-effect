"""Work-tracking task model primitives."""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Dict
from typing import Tuple

from di_effect_core.exceptions.configuration.config import ConfigError

# ============================================================================
# Types and Constants
# ============================================================================

TaskState = Tuple[Dict[str, Dict], Dict[str, object]]
DONE_STATUSES = {'done', 'closed', 'resolved'}

# ============================================================================
# Public API
# ============================================================================


def label_token(value: str) -> str:
    """Normalize text into a label-safe token."""
    token = re.sub(r'[^a-z0-9._-]+', '-', str(value or '').strip().lower())
    token = re.sub(r'-{2,}', '-', token).strip('-')
    return token or 'unknown'


def payload_task_id(payload: object) -> str:
    """Extract and validate task id from a payload."""
    task_id = str(getattr(payload, 'task_id', '') or '').strip()
    if not task_id:
        raise ConfigError('Task adapter payload missing task_id', key='task_id')
    return task_id


def payload_status(payload: object) -> str:
    """Resolve normalized status from payload with a safe default."""
    status = str(getattr(payload, 'status', '') or '').strip().lower()
    return status or 'next'
