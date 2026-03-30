"""Shared emission helpers for check scripts.

Responsibility: Emit stable failure, error, skip, notice, and success output for terminal users.
Usage: Import emit helpers from check scripts that need governed terminal output.
Boundary: Stream writes only; no validation logic or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Any
from typing import List
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import Tuple

import di_effect_tooling.cli.check_rendering as _rendering
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'emit_check_error',
    'emit_check_failure_report',
    'emit_check_notice',
    'emit_check_skip',
    'emit_check_success',
    'emit_check_usage',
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
    sections = _check_failure_sections(
        rows=rows,
        issues=issues,
        hint=hint,
        issue_title=issue_title,
    )
    emit_report(
        render_report_payload(title, sections),
        level='error',
        report_type='check_failure',
        report_title=title,
        report_sections=sections,
    )


def emit_check_usage(title: str, *, usage: str, description: Optional[str] = None) -> None:
    """Emit one structured usage/help report for a check script.

    Args:
        title (str): Human-facing check title.
        usage (str): Canonical command usage string.
        description (Optional[str]): Optional purpose or behavior summary.
    """
    sections = _check_usage_sections(usage=usage, description=description)
    emit_report(
        render_report_payload(title, sections),
        report_type='check_usage',
        report_title=title,
        report_sections=sections,
    )


def emit_check_error(title: str, *, reason: str, file: Optional[TextIO] = None) -> None:
    """Emit one compact fatal error line for a check script.

    Args:
        title (str): Human-facing check title.
        reason (str): Fatal error reason.
        file (Optional[TextIO]): Optional output stream override.
    """
    emit_line(
        _rendering.render_check_error(title, reason=reason),
        file=sys.stderr if file is None else file,
        level='error',
    )


def emit_check_notice(title: str, *, notice: str) -> None:
    """Emit one compact adaptive notice line for a check script.

    Args:
        title (str): Human-facing check title.
        notice (str): Adaptive execution note for the user.
    """
    emit_line(_rendering.render_check_notice(title, notice=notice))


def emit_check_skip(title: str, *, reason: str) -> None:
    """Emit one compact skip/no-op line for a check script.

    Args:
        title (str): Human-facing check title.
        reason (str): Why the check did not run.
    """
    emit_line(_rendering.render_check_skip(title, reason=reason))


def emit_check_success(title: str, *, detail: Optional[str] = None) -> None:
    """Emit one compact success line for a check script.

    Args:
        title (str): Human-facing check title.
        detail (Optional[str]): Optional success detail.
    """
    emit_line(_rendering.render_check_success(title, detail=detail))


def render_check_failure_report(
    title: str,
    *,
    rows: Sequence[Tuple[str, Any]] = (),
    issues: Sequence[str] = (),
    hint: Optional[str] = None,
    issue_title: str = 'Issues',
) -> str:
    """Render one structured failure report for a check script.

    Args:
        title (str): Report title.
        rows (Sequence[Tuple[str, Any]]): Extra summary rows.
        issues (Sequence[str]): Concrete issue list.
        hint (Optional[str]): Optional remediation hint.
        issue_title (str): Title for the issue section.

    Returns:
        str: Human-facing report text.
    """
    return render_report_payload(
        title,
        _check_failure_sections(
            rows=rows,
            issues=issues,
            hint=hint,
            issue_title=issue_title,
        ),
    )


def render_check_usage(title: str, *, usage: str, description: Optional[str] = None) -> str:
    """Render one structured usage/help report for a check script.

    Args:
        title (str): Human-facing check title.
        usage (str): Canonical command usage string.
        description (Optional[str]): Optional purpose or behavior summary.

    Returns:
        str: Human-facing report text.
    """
    return render_report_payload(title, _check_usage_sections(usage=usage, description=description))


def _check_failure_sections(
    *,
    rows: Sequence[Tuple[str, Any]] = (),
    issues: Sequence[str] = (),
    hint: Optional[str] = None,
    issue_title: str = 'Issues',
) -> List[dict]:
    summary_rows: List[Tuple[str, Any]] = [('Status', 'failed')]
    summary_rows.extend(rows)
    summary_rows.append(('Issues', len(issues)))
    sections = [section_payload('Summary', rows=summary_rows)]
    if issues:
        sections.append(section_payload(issue_title, bullets=issues))
    if hint:
        sections.append(section_payload('Hint', bullets=[hint]))
    return sections


def _check_usage_sections(*, usage: str, description: Optional[str] = None) -> List[dict]:
    sections = [section_payload('Usage', body=[usage])]
    if description:
        sections.append(section_payload('Purpose', body=[description]))
    return sections


render_check_error = _rendering.render_check_error
render_check_notice = _rendering.render_check_notice
render_check_skip = _rendering.render_check_skip
render_check_success = _rendering.render_check_success
