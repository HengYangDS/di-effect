"""Command result rendering.

Responsibility: Render one command result as a human frame or a machine document on standard output.
Usage: Build the result value, then call emit_frame for a person or emit_document for a program.
Boundary: Standard output only; diagnostics go to di_effect_stdlib.logging.diagnostics.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
import unicodedata
from collections.abc import Mapping
from collections.abc import Sequence

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document

# ============================================================================
# Types and Constants
# ============================================================================

_INDENT = 2
_ROW_GAP = " : "
_EMPTY_VALUE = "-"
_DEFAULT_WIDTH = 80
_WIDTH_ENV = "COLUMNS"

# ============================================================================
# Public API
# ============================================================================


def render_frame(command: str, state: str, rows: Sequence[tuple[str, object]] = ()) -> str:
    """Render the human frame: command and state first, then wrapped aligned labelled fields."""
    width = _display_width()
    label_width = max((_cell_width(str(label)) for label, _ in rows), default=0)
    prefix_width = _INDENT + label_width + len(_ROW_GAP)
    body_width = max(1, width - prefix_width)
    lines = [f"{command}: {state}"]
    for label, value in rows:
        label_text = str(label)
        pad = " " * (label_width - _cell_width(label_text))
        first = True
        for part in _value_text(value).splitlines() or [""]:
            for chunk in _wrap(part, body_width):
                if first:
                    lines.append(f"{' ' * _INDENT}{label_text}{pad}{_ROW_GAP}{chunk}")
                    first = False
                else:
                    lines.append(f"{' ' * prefix_width}{chunk}")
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
    if isinstance(value, Mapping):
        return dump_json_document(dict(value), indent=None, ensure_ascii=True)
    if isinstance(value, (list, tuple)):
        return dump_json_document(list(value), indent=None, ensure_ascii=True)
    return str(value)


def _display_width() -> int:
    columns = _terminal_columns()
    if columns:
        return columns
    raw = os.environ.get(_WIDTH_ENV, "").strip()
    if raw.isdigit() and int(raw) > 0:
        return int(raw)
    return _DEFAULT_WIDTH


def _terminal_columns() -> int:
    try:
        columns = os.get_terminal_size(sys.stdout.fileno()).columns
    except AttributeError, OSError, ValueError:
        return 0
    return max(0, columns)


def _wrap(text: str, limit: int) -> list[str]:
    if _cell_width(text) <= limit:
        return [text]
    chunks: list[str] = []
    rest = text
    while _cell_width(rest) > limit:
        cut = 0
        cells = 0
        space_at = 0
        for index, char in enumerate(rest):
            char_width = _char_width(char)
            if cells + char_width > limit and cut > 0:
                break
            cells += char_width
            cut = index + 1
            if char == " " and index > 0:
                space_at = index
        if space_at > 0:
            cut = space_at
        chunks.append(rest[:cut].rstrip())
        rest = rest[cut:].lstrip()
    chunks.append(rest)
    return chunks


def _cell_width(text: str) -> int:
    return sum(_char_width(char) for char in text)


def _char_width(char: str) -> int:
    if unicodedata.combining(char):
        return 0
    return 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
