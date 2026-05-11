"""Shared task-acceptance contract.

Responsibility: Define canonical normalization for stored acceptance rows and user-facing shorthand task input.
Usage: Use normalize_task_acceptance_rows() for stored payloads and parse_task_acceptance_input() for CLI/task creation surfaces.
Boundary: Pure task-contract normalization only; no IO, rendering, or CLI wiring.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List

# ============================================================================
# Public API
# ============================================================================


def normalize_task_acceptance_rows(value: object) -> List[str]:
    """Normalize stored acceptance rows into unique ordered text entries."""
    if value is None:
        return []
    if isinstance(value, str):
        candidates = [value]
    elif isinstance(value, (list, tuple)):
        candidates = [str(item) for item in value]
    else:
        return []
    rows: List[str] = []
    seen = set()
    for item in candidates:
        token = str(item or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        rows.append(token)
    return rows


def parse_task_acceptance_input(value: object) -> List[str]:
    """Parse shorthand task acceptance input into unique ordered rows."""
    if value is None:
        return []
    if isinstance(value, str):
        candidates = [value]
    elif isinstance(value, (list, tuple)):
        candidates = [str(item) for item in value]
    else:
        candidates = [str(value)]
    rows: List[str] = []
    for item in candidates:
        for line in str(item).replace('\r', '\n').split('\n'):
            rows.extend(line.split(','))
    return normalize_task_acceptance_rows(rows)
