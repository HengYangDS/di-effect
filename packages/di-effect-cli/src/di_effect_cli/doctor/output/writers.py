"""Doctor output writers.

Responsibility: Write doctor command payloads to stdout or files.
Usage: Use when emitting doctor command output.
Boundary: Does not parse or validate payloads.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_cli.console import rich_print
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.presentation import write_stdout

# ============================================================================
# Public API
# ============================================================================


def write_output(path: str, payload: str) -> None:
    """Write formatted output to stdout or a file."""
    if path == "-":
        rich_print(payload)
        return
    write_text(Path(path).resolve(), payload, encoding="utf-8", ensure_parent=True)


def write_plain_output(path: str | None, payload: str) -> None:
    """Write plain text output to stdout or a file."""
    if path is None or path == "-":
        write_stdout(payload)
        return
    write_text(Path(path).resolve(), payload, encoding="utf-8", ensure_parent=True)
