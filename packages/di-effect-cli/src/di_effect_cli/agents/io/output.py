"""control-plane console output helpers.

Responsibility: Emit errors or JSON output for control-plane CLI commands.
Usage: Use fail() for stderr output and emit_json() for JSON/JSONL output.
Boundary: No CLI parsing or process exit handling.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Any
from typing import Mapping

from di_effect_cli.agents.io.json import dump_json

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'emit_json',
    'fail',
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
    sys.stderr.write(message + '\n')
    return code


def emit_json(payload: Mapping[str, Any], *, json_lines: bool) -> None:
    """Emit JSON payloads honoring json/json_lines modes.

    Args:
        payload (Mapping[str, Any]): Payload to emit.
        json_lines (bool): Whether to emit JSONL single-line output.
    """
    output = dump_json(payload, indent=None if json_lines else 2, compact=json_lines)
    sys.stdout.write(output + '\n')

