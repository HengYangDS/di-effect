"""Decision-record body metadata order helpers.

Responsibility: normalize ADR/DEC body metadata blocks to the shared authoring order.
Usage: imported by decision create/update runtimes.
Boundary: body metadata block ordering only; semantic ledger and frontmatter validation stay with
their dedicated runtimes.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

_FIELD_RE = re.compile(r'^-\s+\*\*(?P<name>[^*]+)\*\*:[ \t]*(?P<value>.*?)[ \t]*$')
_HEADING_RE = re.compile(r'^#\s+(?P<kind>ADR|DEC)-\d{3}:')
_METADATA_FIELD_ORDER = {
    'ADR': (
        'Decision Makers',
        'Priority',
        'Status',
        'Decision Date',
        'Decision Version',
        'Decision Change Date',
        'Record Review Date',
        'Supersedes',
        'Superseded By',
        'Scope',
        'Constraints',
        'Reference map',
    ),
    'DEC': (
        'Decision Makers',
        'Status',
        'Decision Date',
        'Decision Version',
        'Decision Change Date',
        'Record Review Date',
        'Supersedes',
        'Superseded By',
        'Scope',
        'Reference map',
    ),
}

# ============================================================================
# Public API
# ============================================================================


def normalize_decision_metadata_block(text: str, kind: str) -> str:
    """Return text with the first ADR/DEC body metadata block in canonical order."""
    order = _METADATA_FIELD_ORDER.get(kind)
    if order is None:
        return text
    lines = text.splitlines()
    heading_index = _h1_index(lines)
    if heading_index is None:
        return text
    block_range = _metadata_block_range(lines, heading_index + 1)
    if block_range is None:
        return text
    start, end = block_range
    block = lines[start:end]
    by_field: Dict[str, str] = {}
    unknown: List[str] = []
    for line in block:
        match = _FIELD_RE.match(line)
        if match is None:
            unknown.append(line)
            continue
        field = match.group('name').strip()
        if field in order:
            by_field[field] = line
        else:
            unknown.append(line)
    rendered = [by_field[field] for field in order if field in by_field]
    rendered.extend(unknown)
    if rendered == block:
        return text
    lines[start:end] = rendered
    return '\n'.join(lines).rstrip() + '\n'


def decision_metadata_field_order(kind: str) -> Sequence[str]:
    """Return the canonical body metadata field order for one decision family."""
    return _METADATA_FIELD_ORDER.get(kind, ())


# ============================================================================
# Private Helpers
# ============================================================================


def _h1_index(lines: List[str]) -> Optional[int]:
    for index, line in enumerate(lines):
        if _HEADING_RE.match(line):
            return index
    return None


def _metadata_block_range(lines: List[str], start_at: int) -> Optional[Tuple[int, int]]:
    start: Optional[int] = None
    for index in range(start_at, len(lines)):
        line = lines[index]
        if start is None:
            if not line.strip():
                continue
            if _FIELD_RE.match(line):
                start = index
                continue
            return None
        if not _FIELD_RE.match(line):
            return start, index
    if start is None:
        return None
    return start, len(lines)
