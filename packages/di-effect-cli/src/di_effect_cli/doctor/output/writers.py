"""Doctor output writers.

Responsibility: Write doctor command payloads to stdout or files.
Usage: Use when emitting doctor command output.
Boundary: Does not parse or validate payloads.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Optional

from di_effect_cli.console import rich_print
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path

# ============================================================================
# Public API
# ============================================================================


def write_output(path: str, payload: str) -> None:
    """Write formatted output to stdout or a file."""
    if path == '-':
        rich_print(payload)
        return
    write_text_path(path, payload, encoding='utf-8', ensure_parent=True)


def write_plain_output(path: Optional[str], payload: str) -> None:
    """Write plain text output to stdout or a file."""
    if path is None or path == '-':
        sys.stdout.write(payload)
        sys.stdout.flush()
        return
    write_text_path(path, payload, encoding='utf-8', ensure_parent=True)
