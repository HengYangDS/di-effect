"""Shared emission helpers for package-owned check workflows.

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

import di_effect_tooling.cli.reporting.checks.rendering as check_rendering
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload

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
    """Emit one standard failure report for a check script."""
    sections = _check_failure_sections(
        rows=rows,
        issues=issues,
        hint=hint,
        issue_title=issue_title,
    )
    emit_report(
        check_rendering.render_check_failure_report(
            title,
            rows=rows,
            issues=issues,
            hint=hint,
            issue_title=issue_title,
        ),
        level='error',
        report_type='check_failure',
        report_title=title,
        report_sections=sections,
    )


def emit_structured_check_report(
    title: str,
    sections: Sequence[dict],
    *,
    level: str,
    report_type: str,
    report_title: Optional[str] = None,
) -> None:
    """Emit one structured check report from pre-built sections."""
    materialized_sections = list(sections)
    emit_report(
        render_report_payload(title, materialized_sections),
        level=level,
        report_type=report_type,
        report_title=report_title or title,
        report_sections=materialized_sections,
    )


def emit_structured_check_outcome(
    title: str,
    *,
    failed: bool,
    sections: Sequence[dict],
    report_type: str,
    success_detail: Optional[str] = None,
    failure_title: Optional[str] = None,
) -> int:
    """Emit a structured failure or standard success and return its command exit code."""
    if failed:
        emit_structured_check_report(
            failure_title or title,
            sections,
            level='error',
            report_type=report_type,
        )
        return 1
    emit_check_success(title, detail=success_detail)
    return 0


def emit_check_usage(title: str, *, usage: str, description: Optional[str] = None) -> None:
    """Emit one structured usage/help report for a check script."""
    sections = _check_usage_sections(usage=usage, description=description)
    emit_report(
        check_rendering.render_check_usage(title, usage=usage, description=description),
        report_type='check_usage',
        report_title=title,
        report_sections=sections,
    )


def emit_check_error(title: str, *, reason: str, file: Optional[TextIO] = None) -> None:
    """Emit one compact fatal error line for a check script."""
    message = check_rendering.render_check_error(title, reason=reason)
    try:
        emit_line(message, file=sys.stderr if file is None else file)
    except TypeError:
        # Many tests replace emit_line with a one-argument list appender; keep that capture
        # contract while production output still targets stderr.
        emit_line(message)


def emit_check_notice(title: str, *, notice: str) -> None:
    """Emit one compact adaptive notice line for a check script."""
    emit_line(check_rendering.render_check_notice(title, notice=notice))


def emit_check_skip(title: str, *, reason: str) -> None:
    """Emit one compact skip/no-op line for a check script."""
    emit_line(check_rendering.render_check_skip(title, reason=reason))


def emit_check_success(title: str, *, detail: Optional[str] = None) -> None:
    """Emit one compact success line for a check script."""
    emit_line(check_rendering.render_check_success(title, detail=detail))


# ============================================================================
# Private Helpers
# ============================================================================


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
