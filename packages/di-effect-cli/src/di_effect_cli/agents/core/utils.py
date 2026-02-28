"""ACP-2 utility helpers.

Responsibility: Provide small helpers for ACP-2 command validation and JSON serialization.
Usage: Use for task id validation, agent id lookup, and JSON read/write helpers.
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
    'dump_json',
    'emit_json',
    'fail',
    'get_agent_id',
    'json_line',
    'read_json',
    'validate_task_id',
    'write_json',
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


def dump_json(
    payload: Mapping[str, Any],
    *,
    indent: Optional[int] = None,
    compact: bool = False,
) -> str:
    """Serialize a payload to JSON with standard repo defaults.

    Args:
        payload (Mapping[str, Any]): Payload to serialize.
        indent (Optional[int]): Indentation level (None for compact output).
        compact (bool): When True, emit compact separators.

    Returns:
        str: JSON string.
    """
    if compact:
        return json.dumps(payload, ensure_ascii=True, separators=(',', ':'))
    if indent is not None:
        return json.dumps(payload, ensure_ascii=True, indent=indent)
    return json.dumps(payload, ensure_ascii=True)


def json_line(payload: Mapping[str, Any]) -> str:
    """Return a compact JSON line with a trailing newline.

    Args:
        payload (Mapping[str, Any]): Payload to serialize.

    Returns:
        str: JSON-encoded line.
    """
    return dump_json(payload, compact=True) + '\n'


def write_json(
    path: Path,
    payload: Mapping[str, Any],
    *,
    indent: int = 2,
    mode: str = 'w',
) -> None:
    """Write a JSON payload to a file with a trailing newline.

    Args:
        path (Path): JSON file path.
        payload (Mapping[str, Any]): Payload to serialize.
        indent (int): Indentation level for the JSON output.
        mode (str): File mode (use 'x' for exclusive creation).
    """
    payload_text = dump_json(payload, indent=indent) + '\n'
    with path.open(mode, encoding='utf-8') as handle:
        handle.write(payload_text)


def emit_json(payload: Mapping[str, Any], *, json_lines: bool) -> None:
    """Emit JSON payloads honoring json/json_lines modes.

    Args:
        payload (Mapping[str, Any]): Payload to emit.
        json_lines (bool): Whether to emit JSONL single-line output.
    """
    output = dump_json(payload, indent=None if json_lines else 2, compact=json_lines)
    print(output)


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
