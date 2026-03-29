"""Strict Ruff baseline helpers.

Responsibility: normalize and compare grandfathered Ruff debt for strict-audit workflows.
Usage: imported by strict-audit runners and tests.
Boundary: pure data shaping only; no filesystem or subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Sequence
from typing import Set
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ruff_baseline_items',
    'ruff_key',
    'ruff_new_findings',
]

# ============================================================================
# Types and Constants
# ============================================================================

_RUFF_COUNT_PREFIX = 'COUNT\t'
_RUFF_COUNT_PARTS = 4
_RUFF_LEGACY_KEY_PARTS = 5

# ============================================================================
# Public API
# ============================================================================


def ruff_key(diagnostic: Dict[str, Any]) -> str:
    """Return a stable legacy key for one Ruff diagnostic.

    Args:
        diagnostic (Dict[str, Any]): Ruff diagnostic payload.

    Returns:
        str: Stable legacy key used by the baseline tracker.
    """
    return '{path}:{line}:{column}:{code}:{message}'.format(**diagnostic)


def ruff_baseline_items(diagnostics: Sequence[Dict[str, Any]]) -> Set[str]:
    """Return canonical Ruff baseline items for the current diagnostics.

    Args:
        diagnostics (Sequence[Dict[str, Any]]): Ruff diagnostics to normalize.

    Returns:
        Set[str]: Canonical baseline items grouped by path and code.
    """
    state = _ruff_baseline_state({ruff_key(item) for item in diagnostics})
    items: Set[str] = set()
    for (path, code), count in sorted(state.items()):
        items.add(_ruff_count_key(path, code, count))
    return items


def ruff_new_findings(
    diagnostics: Sequence[Dict[str, Any]],
    baseline_items: Set[str],
) -> List[str]:
    """Return Ruff regressions compared with the tracked baseline.

    Args:
        diagnostics (Sequence[Dict[str, Any]]): Current Ruff diagnostics.
        baseline_items (Set[str]): Tracked Ruff baseline items.

    Returns:
        List[str]: Regression messages for counts above baseline.
    """
    current = _ruff_baseline_state({ruff_key(item) for item in diagnostics})
    baseline = _ruff_baseline_state(baseline_items)
    regressions: List[str] = []
    for (path, code), count in sorted(current.items()):
        baseline_count = baseline.get((path, code), 0)
        if count > baseline_count:
            regressions.append(
                '{0} {1}: count {2} > baseline {3}'.format(path, code, count, baseline_count)
            )
    return regressions


# ============================================================================
# Private Helpers
# ============================================================================


def _ruff_count_key(path: str, code: str, count: int) -> str:
    """Serialize one canonical Ruff count-baseline entry.

    Args:
        path (str): Diagnostic source path.
        code (str): Ruff rule code.
        count (int): Diagnostic count for the path/code pair.

    Returns:
        str: Canonical count-based baseline entry.
    """
    return '{0}{1}\t{2}\t{3}'.format(
        _RUFF_COUNT_PREFIX,
        path.replace('\\', '/'),
        code.strip(),
        count,
    )


def _ruff_baseline_state(items: Set[str]) -> Dict[Tuple[str, str], int]:
    """Return normalized Ruff debt counts keyed by `(path, code)`.

    Args:
        items (Set[str]): Baseline entries in legacy or count form.

    Returns:
        Dict[Tuple[str, str], int]: Normalized counts grouped by path and rule code.
    """
    counts: Dict[Tuple[str, str], int] = {}
    for item in items:
        stripped = item.strip()
        if not stripped:
            continue
        if stripped.startswith(_RUFF_COUNT_PREFIX):
            parts = stripped.split('\t', 3)
            if len(parts) != _RUFF_COUNT_PARTS:
                continue
            _prefix, path, code, count_text = parts
            try:
                count = int(count_text)
            except ValueError:
                continue
            key = (path.replace('\\', '/'), code.strip())
            counts[key] = max(counts.get(key, 0), count)
            continue
        parts = stripped.split(':', 4)
        if len(parts) != _RUFF_LEGACY_KEY_PARTS:
            continue
        path, _line, _column, code, _message = parts
        key = (path.replace('\\', '/'), code.strip())
        counts[key] = counts.get(key, 0) + 1
    return counts
