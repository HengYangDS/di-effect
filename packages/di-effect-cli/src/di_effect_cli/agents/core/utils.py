"""ACP-2 utility helpers.

Responsibility: Provide small helpers for ACP-2 command validation and input handling.
Usage: Use for task id validation, agent id lookup, and simple JSON reads.
Boundary: Does not own coordination policy or persistence.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import sys
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_cli.agents.core.constants import TASK_ID_RE

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'emit_json',
    'fail',
    'get_agent_id',
    'read_json',
    'validate_task_id',
]

# ============================================================================
# Public API
# ============================================================================


def fail(message: str, code: int = 1) -> int:
    """Emit an error message and return the exit code.

    Args:
        message (str): Error message to emit.
        code (int): Exit code to return.

    Returns:
        int: Exit code value.
    """
    print(message, file=sys.stderr)
    return code


def emit_json(payload: Mapping[str, Any], *, json_lines: bool) -> None:
    """Emit JSON payloads honoring json/json_lines modes.

    Args:
        payload (Mapping[str, Any]): Payload to emit.
        json_lines (bool): Whether to emit JSONL single-line output.
    """
    if json_lines:
        print(json.dumps(payload, ensure_ascii=True, separators=(',', ':')))
    else:
        print(json.dumps(payload, ensure_ascii=True, indent=2))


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


def get_agent_id(args: Any) -> Optional[str]:
    """Return the agent id from args or environment.

    Args:
        args (Any): Parsed CLI arguments with an agent attribute.

    Returns:
        Optional[str]: Agent id when available.
    """
    return args.agent or os.environ.get('AGENT_ID')


def read_json(path: Path) -> Optional[Dict[str, Any]]:
    """Read a JSON file and return a mapping.

    Args:
        path (Path): JSON file path.

    Returns:
        Optional[Dict[str, Any]]: Parsed JSON mapping or None on failure.
    """
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None
