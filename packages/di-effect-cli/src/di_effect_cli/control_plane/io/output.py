"""Control-plane console output helpers.

Responsibility: Emit errors or JSON output for control-plane CLI commands.
Usage: Use fail() for stderr output and emit_json() for JSON/JSONL output.
Boundary: No CLI parsing or process exit handling.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Mapping
from typing import Any

from di_effect_cli.control_plane.io.json import dump_json

# ============================================================================
# Public API
# ============================================================================


def fail(message: str, code: int = 1) -> int:
    """Emit an error message and return the exit code."""
    sys.stderr.write(message + '\n')
    return code


def emit_json(payload: Mapping[str, Any], *, json_lines: bool) -> None:
    """Emit JSON payloads honoring json/json_lines modes."""
    output = dump_json(payload, indent=None if json_lines else 2, compact=json_lines)
    sys.stdout.write(output + '\n')
