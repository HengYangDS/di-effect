"""Opportunity-sync skip-summary helpers.

Responsibility: Summarize already-open sync skips into freshness visibility buckets.
Usage: Call from local-first sync-report interpreters when projecting operator-facing summaries.
Boundary: Pure report-data interpretation only; no filesystem, provider, or CLI side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = ['summarize_open_skip_breakdown']

# ============================================================================
# Public API
# ============================================================================


def summarize_open_skip_breakdown(
    *,
    skip_reasons: object,
    skipped: object,
    stale_hours: object,
) -> Dict[str, object]:
    """Summarize already-open skips into fresh/stale/unknown visibility buckets.

    Args:
        skip_reasons (object): Raw reason-to-count mapping.
        skipped (object): Planning skipped-decision rows.
        stale_hours (object): Stale threshold in hours.

    Returns:
        Dict[str, object]: Open-skip count breakdown.
    """
    open_skip_count = int(_normalize_skip_reasons(skip_reasons).get('already_open') or 0)
    stale_threshold = _parse_non_negative_float(stale_hours)
    fresh_open_skip_count = 0
    stale_open_skip_count = 0
    unknown_open_skip_count = 0
    remaining = open_skip_count
    for row in skipped if isinstance(skipped, list) else []:
        if remaining <= 0 or not isinstance(row, dict) or not _is_already_open_skip_row(row):
            continue
        remaining -= 1
        age_hours = _parse_non_negative_float(row.get('age_hours'))
        if age_hours is None or stale_threshold is None:
            unknown_open_skip_count += 1
        elif age_hours >= stale_threshold:
            stale_open_skip_count += 1
        else:
            fresh_open_skip_count += 1
    unknown_open_skip_count += max(0, remaining)
    return {
        'open_skip_count': open_skip_count,
        'fresh_open_skip_count': fresh_open_skip_count,
        'stale_open_skip_count': stale_open_skip_count,
        'unknown_open_skip_count': unknown_open_skip_count,
        'open_skip_summary': _format_open_skip_summary(
            total=open_skip_count,
            fresh_open=fresh_open_skip_count,
            stale_open=stale_open_skip_count,
            unknown=unknown_open_skip_count,
        ),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_skip_reasons(raw: object) -> Dict[str, int]:
    """Normalize raw skip reasons into a stable reason-to-count map.

    Args:
        raw (object): Raw skip-reason mapping.

    Returns:
        Dict[str, int]: Normalized reason counts.
    """
    if not isinstance(raw, dict):
        return {}
    normalized: Dict[str, int] = {}
    for key, value in raw.items():
        reason = str(key or '').strip()
        if not reason:
            continue
        try:
            count = int(value or 0)
        except (TypeError, ValueError):
            continue
        if count > 0:
            normalized[reason] = count
    return normalized


def _is_already_open_skip_row(row: Dict[str, object]) -> bool:
    """Return whether one skipped-decision row represents an already-open convergence.

    Args:
        row (Dict[str, object]): Skipped-decision row.

    Returns:
        bool: True when the row represents an already-open convergence.
    """
    reason = str(row.get('reason') or '').strip()
    if reason:
        return reason == 'already_open'
    trace = row.get('filter_trace')
    return isinstance(trace, dict) and str(trace.get('reason') or '').strip() == 'already_open'


def _parse_non_negative_float(raw: object) -> Optional[float]:
    """Parse one non-negative float value, returning ``None`` for invalid inputs.

    Args:
        raw (object): Candidate numeric value.

    Returns:
        Optional[float]: Parsed non-negative float, or None.
    """
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    return max(0.0, value)


def _format_open_skip_summary(*, total: int, fresh_open: int, stale_open: int, unknown: int) -> str:
    """Format already-open skip freshness as total(bucket:count, ...).

    Args:
        total (int): Total already-open skip count.
        fresh_open (int): Fresh-open skip count.
        stale_open (int): Stale-open skip count.
        unknown (int): Unknown-age skip count.

    Returns:
        str: Compact open-skip freshness summary.
    """
    open_total = int(total or 0)
    if open_total <= 0:
        return '0(none)'
    parts: List[str] = []
    for label, value in (
        ('fresh_open', fresh_open),
        ('stale_open', stale_open),
        ('unknown', unknown),
    ):
        count = int(value or 0)
        if count > 0:
            parts.append('{0}:{1}'.format(label, count))
    return '{0}({1})'.format(open_total, ', '.join(parts or ['none']))
