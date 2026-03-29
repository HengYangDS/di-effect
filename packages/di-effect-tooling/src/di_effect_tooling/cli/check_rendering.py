"""Shared rendering helpers for check scripts.

Responsibility: Render stable failure, error, skip, notice, and success output for terminal users.
Usage: Import render helpers when tests or checks need deterministic human-facing check text.
Boundary: Presentation only; no stream writes, validation logic, or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'render_check_error',
    'render_check_failure_report',
    'render_check_notice',
    'render_check_skip',
    'render_check_success',
    'render_check_usage',
]

# ============================================================================
# Public API
# ============================================================================


def render_check_failure_report(
    title: str,
    *,
    rows: Sequence[Tuple[str, Any]] = (),
    issues: Sequence[str] = (),
    hint: Optional[str] = None,
    issue_title: str = 'Issues',
) -> str:
    """Render one standard failure report for a check script.

    Args:
        title (str): Report title.
        rows (Sequence[Tuple[str, Any]]): Extra summary rows.
        issues (Sequence[str]): Concrete issue list.
        hint (Optional[str]): Optional remediation hint.
        issue_title (str): Title for the issue section.

    Returns:
        str: Human-facing report text.
    """
    summary_rows: List[Tuple[str, Any]] = [('Status', 'failed')]
    summary_rows.extend(rows)
    summary_rows.append(('Issues', len(issues)))
    sections = [render_section('Summary', rows=summary_rows)]
    if issues:
        sections.append(render_section(issue_title, bullets=issues))
    if hint:
        sections.append(render_section('Hint', bullets=[hint]))
    return render_report(title, sections)


def render_check_usage(title: str, *, usage: str, description: Optional[str] = None) -> str:
    """Render one structured usage/help report for a check script.

    Args:
        title (str): Human-facing check title.
        usage (str): Canonical command usage string.
        description (Optional[str]): Optional purpose or behavior summary.

    Returns:
        str: Human-facing usage report text.
    """
    sections = [render_section('Usage', body=[usage])]
    if description:
        sections.append(render_section('Purpose', body=[description]))
    return render_report(title, sections)


def render_check_error(title: str, *, reason: str) -> str:
    """Render one compact fatal error line for a check script.

    Args:
        title (str): Human-facing check title.
        reason (str): Fatal error reason.

    Returns:
        str: One stable error line.
    """
    reason_text = str(reason).strip().rstrip('.')
    if not reason_text:
        return f'{title} error.'
    return f'{title} error: {reason_text}.'


def render_check_notice(title: str, *, notice: str) -> str:
    """Render one compact adaptive notice line for a check script.

    Args:
        title (str): Human-facing check title.
        notice (str): Adaptive execution note for the user.

    Returns:
        str: One stable notice line.
    """
    notice_text = str(notice).strip().rstrip('.')
    if not notice_text:
        return f'{title} notice.'
    return f'{title} notice: {notice_text}.'


def render_check_skip(title: str, *, reason: str) -> str:
    """Render one compact skip/no-op line for a check script.

    Args:
        title (str): Human-facing check title.
        reason (str): Why the check did not run.

    Returns:
        str: One stable skip line.
    """
    reason_text = str(reason).strip().rstrip('.')
    if not reason_text:
        return f'{title} skipped.'
    return f'{title} skipped: {reason_text}.'


def render_check_success(title: str, *, detail: Optional[str] = None) -> str:
    """Render one compact success line for a check script.

    Args:
        title (str): Human-facing check title.
        detail (Optional[str]): Optional success detail.

    Returns:
        str: One stable success line.
    """
    detail_text = str(detail or '').strip().rstrip('.')
    if not detail_text:
        return f'{title} passed.'
    return f'{title} passed: {detail_text}.'
