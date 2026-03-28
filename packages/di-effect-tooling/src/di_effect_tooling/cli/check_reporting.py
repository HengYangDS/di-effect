"""Shared human-facing report helpers for check scripts.

Responsibility: Render stable failure, skip, and notice output for terminal users.
Usage: Import report helpers from check scripts with repeated issue lists or adaptive notices.
Boundary: Presentation only; no validation logic or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'emit_check_failure_report',
    'emit_check_notice',
    'emit_check_skip',
    'render_check_failure_report',
    'render_check_notice',
    'render_check_skip',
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


def emit_check_failure_report(
    title: str,
    *,
    rows: Sequence[Tuple[str, Any]] = (),
    issues: Sequence[str] = (),
    hint: Optional[str] = None,
    issue_title: str = 'Issues',
) -> None:
    """Emit one standard failure report for a check script.

    Args:
        title (str): Report title.
        rows (Sequence[Tuple[str, Any]]): Extra summary rows.
        issues (Sequence[str]): Concrete issue list.
        hint (Optional[str]): Optional remediation hint.
        issue_title (str): Title for the issue section.
    """
    emit_report(
        render_check_failure_report(
            title,
            rows=rows,
            issues=issues,
            hint=hint,
            issue_title=issue_title,
        ),
        level='error',
    )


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
        return '{0} notice.'.format(title)
    return '{0} notice: {1}.'.format(title, notice_text)


def emit_check_notice(title: str, *, notice: str) -> None:
    """Emit one compact adaptive notice line for a check script.

    Args:
        title (str): Human-facing check title.
        notice (str): Adaptive execution note for the user.
    """
    emit_line(render_check_notice(title, notice=notice))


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
        return '{0} skipped.'.format(title)
    return '{0} skipped: {1}.'.format(title, reason_text)


def emit_check_skip(title: str, *, reason: str) -> None:
    """Emit one compact skip/no-op line for a check script.

    Args:
        title (str): Human-facing check title.
        reason (str): Why the check did not run.
    """
    emit_line(render_check_skip(title, reason=reason))
