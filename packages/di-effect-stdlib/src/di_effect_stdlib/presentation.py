"""Command result rendering.

Responsibility: Render one command result as a human frame or a machine document on standard output.
Usage: Build the result value, then call emit_frame for a person or emit_document for a program.
Boundary: Standard output only; diagnostics go to di_effect_stdlib.logging.diagnostics.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Mapping
from collections.abc import Sequence

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document

# ============================================================================
# Types and Constants
# ============================================================================

_INDENT = 2
_ROW_GAP = " : "
_EMPTY_VALUE = "-"

# ============================================================================
# Public API
# ============================================================================


def render_frame(command: str, state: str, rows: Sequence[tuple[str, object]] = ()) -> str:
    """Render the human frame: command and state first, then aligned labelled fields."""
    lines = [f"{command}: {state}"]
    width = max((len(str(label)) for label, _ in rows), default=0)
    for label, value in rows:
        parts = _value_text(value).splitlines() or [""]
        lines.append(f"{' ' * _INDENT}{str(label).ljust(width)}{_ROW_GAP}{parts[0]}")
        lines.extend(f"{' ' * (_INDENT + width + len(_ROW_GAP))}{part}" for part in parts[1:])
    return "\n".join(lines) + "\n"


def render_document(document: Mapping[str, object]) -> str:
    """Render the machine document: two-space indent, declared key order, one trailing newline."""
    return dump_json_document(document, indent=_INDENT, ensure_ascii=True, sort_keys=False) + "\n"


def emit_frame(command: str, state: str, rows: Sequence[tuple[str, object]] = ()) -> None:
    """Write the human frame to standard output."""
    write_stdout(render_frame(command, state, rows))


def emit_document(document: Mapping[str, object]) -> None:
    """Write the machine document to standard output."""
    write_stdout(render_document(document))


def write_stdout(text: str) -> None:
    """Write text to standard output and flush it."""
    stream = sys.stdout
    stream.write(text)
    stream.flush()


# ============================================================================
# Private Helpers
# ============================================================================


def _value_text(value: object) -> str:
    if value is None:
        return _EMPTY_VALUE
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value)
