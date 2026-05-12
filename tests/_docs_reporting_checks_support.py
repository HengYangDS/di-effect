"""Shared assertions for docs check reporting tests.

Boundary: test-only helpers for standard docs check lines and failure reports.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import pytest

import di_effect_tooling.cli.reporting.checks.rendering as rendering_module
import di_effect_tooling.cli.reporting.checks.report as reporting_module
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from tests._tooling_reporting_support import capture_emit_lines

# ============================================================================
# Test Data
# ============================================================================

ReportRecord = Tuple[str, Dict[str, object]]
_MISSING = object()

# ============================================================================
# Public API
# ============================================================================


def capture_lines(monkeypatch: pytest.MonkeyPatch) -> List[str]:
    """Capture one-line check output emitted through the shared reporting module."""
    return capture_emit_lines(monkeypatch, reporting_module)


def capture_reports(monkeypatch: pytest.MonkeyPatch) -> List[ReportRecord]:
    """Capture structured check reports emitted through the shared reporting module."""
    reports: List[ReportRecord] = []
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )
    return reports


def assert_check_error(messages: Sequence[str], subject: object, reason: str) -> None:
    """Assert one standard check-error line."""
    assert list(messages) == [
        rendering_module.render_check_error(_check_name(subject), reason=reason)
    ]


def assert_check_skip(messages: Sequence[str], subject: object, reason: str) -> None:
    """Assert one standard check-skip line."""
    assert list(messages) == [
        rendering_module.render_check_skip(_skip_name(subject), reason=reason)
    ]


def assert_check_success(
    messages: Sequence[str],
    subject: object,
    *,
    detail: Optional[str] = None,
) -> None:
    """Assert one standard check-success line."""
    assert list(messages) == [
        rendering_module.render_check_success(_check_name(subject), detail=detail)
    ]


def assert_failure_report(
    reports: Sequence[ReportRecord],
    subject: object,
    *,
    issues: Sequence[str],
    hint: object = _MISSING,
    rows: Sequence[Tuple[str, object]] = (),
    issue_title: str = 'Issues',
) -> None:
    """Assert one standard check-failure report and metadata payload."""
    title = _check_name(subject)
    expected_hint = _check_hint(subject) if hint is _MISSING else hint
    render_kwargs: Dict[str, object] = {
        'rows': rows,
        'issues': issues,
        'issue_title': issue_title,
    }
    if expected_hint is not None:
        render_kwargs['hint'] = expected_hint
    report = assert_failure_metadata(reports, subject)
    assert report == rendering_module.render_check_failure_report(title, **render_kwargs)


def assert_failure_metadata(reports: Sequence[ReportRecord], subject: object) -> str:
    """Assert one standard check-failure metadata payload and return the report text."""
    title = _check_name(subject)
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == title
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']
    return report


def assert_structured_report(
    reports: Sequence[ReportRecord],
    title: str,
    *,
    level: str,
    report_type: str,
    sections: Sequence[dict],
) -> None:
    """Assert one structured check report and metadata payload."""
    assert len(reports) == 1
    report, kwargs = reports[0]
    materialized_sections = list(sections)
    assert report == render_report_payload(title, materialized_sections)
    assert kwargs == {
        'level': level,
        'report_type': report_type,
        'report_title': title,
        'report_sections': materialized_sections,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _check_name(subject: object) -> str:
    """Return the standard check title for a module, config, or literal title."""
    if isinstance(subject, str):
        return subject
    direct_name = getattr(subject, 'CHECK_NAME', None)
    if direct_name is not None:
        return str(direct_name)
    direct_title = getattr(subject, 'CHECK_TITLE', None)
    if direct_title is not None:
        return str(direct_title)
    config = getattr(subject, 'CHECK_CONFIG', subject)
    return str(config.check_name)


def _skip_name(subject: object) -> str:
    """Return the standard skip title for a module, config, or literal title."""
    config = getattr(subject, 'CHECK_CONFIG', subject)
    skip_name = getattr(config, 'skip_name', None)
    if skip_name is not None:
        return str(skip_name)
    return _check_name(subject)


def _check_hint(subject: object) -> Optional[str]:
    """Return the standard failure hint for a module or config when present."""
    direct_hint = getattr(subject, 'FAILURE_HINT', None)
    if direct_hint is not None:
        return str(direct_hint)
    direct_check_hint = getattr(subject, 'CHECK_HINT', None)
    if direct_check_hint is not None:
        return str(direct_check_hint)
    config = getattr(subject, 'CHECK_CONFIG', subject)
    hint = getattr(config, 'hint', None)
    return None if hint is None else str(hint)
