"""Doctor output writers.

Responsibility: Write doctor command payloads to stdout or files.
Usage: Use when emitting doctor command output.
Boundary: Does not parse or validate payloads.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Optional

from di_effect_cli.console import rich_print
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'write_output',
    'write_plain_output',
]

# ============================================================================
# Public API
# ============================================================================


def write_output(path: str, payload: str) -> None:
    """Write formatted output to stdout or a file.

    Args:
        path (str): Output path or "-" for stdout.
        payload (str): Content to emit.
    """
    if path == '-':
        rich_print(payload)
        return
    output_path = Path(path)
    if output_path.parent and not output_path.parent.exists():
        output_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(output_path, payload, encoding='utf-8')


def write_plain_output(path: Optional[str], payload: str) -> None:
    """Write plain text output to stdout or a file.

    Args:
        path (Optional[str]): Output path, "-" for stdout, or None for stdout.
        payload (str): Content to emit.
    """
    if path is None or path == '-':
        sys.stdout.write(payload)
        sys.stdout.flush()
        return
    output_path = Path(path)
    if output_path.parent and not output_path.parent.exists():
        output_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(output_path, payload, encoding='utf-8')
