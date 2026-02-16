"""IO helpers for doctor commands."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Optional

from di_effect_cli.cli import rich_print

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_write_output',
    '_write_plain_output',
]

# ============================================================================
# Private Helpers
# ============================================================================


def _write_output(path: str, payload: str) -> None:
    if path == '-':
        rich_print(payload)
        return
    output_path = Path(path)
    if output_path.parent and not output_path.parent.exists():
        output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(payload, encoding='utf-8')


def _write_plain_output(path: Optional[str], payload: str) -> None:
    if path is None or path == '-':
        sys.stdout.write(payload)
        sys.stdout.flush()
        return
    output_path = Path(path)
    if output_path.parent and not output_path.parent.exists():
        output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(payload, encoding='utf-8')
