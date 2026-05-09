"""Repo ontology validation-support helpers.

Responsibility: provide duplicate-detection primitives shared by RepoOS validation rules.
Usage: import from RepoOS validation helpers that need normalized duplicate reporting.
Boundary: pure in-memory comparison only; no path matching, rendering, or artifact writes.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Sequence

# ============================================================================
# Public API
# ============================================================================


def duplicate_value_issues(
    rows: Iterable[object],
    *,
    key: str,
    label: str,
) -> List[str]:
    """Return duplicate-field issues for frozen row objects."""
    seen: Dict[str, str] = {}
    issues: List[str] = []
    for row in rows:
        value = str(getattr(row, key, '')).strip()
        if not value:
            continue
        normalized = value.lower()
        previous = seen.get(normalized)
        if previous is not None and previous != value:
            issues.append(f'duplicate {label} `{previous}` / `{value}`')
            continue
        if previous is not None:
            issues.append(f'duplicate {label} `{value}`')
            continue
        seen[normalized] = value
    return issues


def duplicate_string_issues(values: Sequence[str], *, label: str) -> List[str]:
    """Return duplicate string-value issues."""
    seen = set()
    issues = []
    for value in values:
        normalized = value.lower()
        if normalized in seen:
            issues.append(f'duplicate {label} `{value}`')
            continue
        seen.add(normalized)
    return issues
