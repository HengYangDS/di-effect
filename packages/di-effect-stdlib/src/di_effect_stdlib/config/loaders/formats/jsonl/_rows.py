"""Private JSONL row iteration helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import Iterator
from typing import List
from typing import Mapping
from typing import Tuple

# ============================================================================
# Private Helpers
# ============================================================================


def _jsonl_payloads(rows: Iterable[Tuple[int, Any]]) -> List[Any]:
    """Return payload values from numbered JSONL rows."""
    return [payload for _line_no, payload in rows]


def _iter_jsonl_non_empty_lines(lines: Iterable[str]) -> Iterator[Tuple[int, str]]:
    """Yield stripped non-empty JSONL lines with line numbers."""
    for line_no, raw_line in enumerate(lines, start=1):
        line = str(raw_line or '').strip()
        if line:
            yield line_no, line


def _iter_jsonl_document_rows(
    lines: Iterable[str],
    *,
    parse_document: Callable[[str], Any],
    skip_invalid: bool,
) -> Iterator[Tuple[int, Any]]:
    """Yield parsed JSON document rows with source line numbers."""
    for line_no, line in _iter_jsonl_non_empty_lines(lines):
        try:
            yield line_no, parse_document(line)
        except ValueError as exc:
            if skip_invalid:
                continue
            raise ValueError(f'Invalid JSONL document at line {line_no}: {exc}') from exc


def _iter_jsonl_mapping_rows(
    lines: Iterable[str],
    *,
    parse_document: Callable[[str], Any],
    skip_invalid: bool,
) -> Iterator[Tuple[int, Dict[str, Any]]]:
    """Yield parsed JSON mapping rows with source line numbers."""
    for line_no, payload in _iter_jsonl_document_rows(
        lines, parse_document=parse_document, skip_invalid=skip_invalid
    ):
        if not isinstance(payload, Mapping):
            if skip_invalid:
                continue
            raise TypeError(f'JSONL row at line {line_no} must be a top-level object.')
        yield line_no, dict(payload)
