"""ACP-2 utility helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import sys
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Optional

from scripts.agents.core.constants import TASK_ID_RE

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_fail',
    '_get_agent_id',
    '_read_json',
    '_validate_task_id',
]

# ============================================================================
# Helpers
# ============================================================================


def _fail(message: str, code: int = 1) -> int:
    print(message, file=sys.stderr)
    return code


def _validate_task_id(task_id: str) -> Optional[str]:
    if not TASK_ID_RE.match(task_id):
        return 'Invalid task id. Use lowercase letters, digits, dash, or underscore.'
    return None


def _get_agent_id(args) -> Optional[str]:
    return args.agent or os.environ.get('AGENT_ID')


def _read_json(path: Path) -> Optional[Dict[str, Any]]:
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None
