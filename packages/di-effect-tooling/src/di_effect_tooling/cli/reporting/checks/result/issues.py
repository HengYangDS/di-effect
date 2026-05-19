"""Issue-sequence check-result reporting adapter.

Responsibility: adapt issue-bearing result objects to the standard check terminal contract.
Usage: call from CLI surfaces whose runtime result exposes ``issues`` and optional ``scope_notice``.
Boundary: report orchestration only; no scanning, scope resolution, or CLI parsing.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Sequence
from typing import Any
from typing import TypeVar

from di_effect_core.diagnostics.checks import IssueCheck
from di_effect_core.diagnostics.checks import IssueCheckResult
from di_effect_tooling.cli.reporting.checks.report import emit_check_failure_report
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_success

# ============================================================================
# Types and Constants
# ============================================================================

TSubject = TypeVar('TSubject')

# ============================================================================
# Public API
# ============================================================================


def emit_scoped_issue_check_result(
    *,
    title: str,
    result: object,
    hint: str | None = None,
    rows: Sequence[tuple[str, Any]] = (),
    issue_title: str = 'Issues',
    success_detail: str | None = None,
) -> int:
    """Emit one issue-sequence result and return its command exit code."""
    scope_notice = str(getattr(result, 'scope_notice', '') or '')
    if scope_notice:
        emit_check_notice(title, notice=scope_notice)
    return _emit_issue_outcome(
        title,
        issues=tuple(getattr(result, 'issues', ()) or ()),
        rows=rows,
        hint=hint,
        issue_title=issue_title,
        success_title=title,
        success_detail=success_detail,
    )


def emit_issue_check_result(result: IssueCheckResult) -> int:
    """Emit one evaluated issue-check result and return the command exit code."""
    return emit_issue_check_outcome(
        result.title,
        issues=tuple(result.messages),
        rows=tuple(result.rows),
        hint=result.hint,
        issue_title=result.issue_title,
        success_title=result.success_title,
        success_detail=result.success_detail,
    )


def emit_issue_check[TSubject](
    title: str,
    subject: TSubject,
    *,
    collect_issues: Callable[[TSubject], Iterable[object]],
    rows: Sequence[tuple[str, Any]] = (),
    rows_provider: Callable[[TSubject], Iterable[tuple[str, Any]]] | None = None,
    hint: str | None = None,
    hint_provider: Callable[[TSubject, Sequence[str]], str | None] | None = None,
    issue_title: str = 'Issues',
    success_title: str | None = None,
    success_detail: str | None = None,
) -> int:
    """Evaluate and emit one issue-check contract."""
    return emit_issue_check_result(
        IssueCheck(
            title,
            collect_issues=collect_issues,
            rows=tuple(rows),
            rows_provider=rows_provider,
            hint=hint,
            hint_provider=hint_provider,
            issue_title=issue_title,
            success_title=success_title,
            success_detail=success_detail,
        ).evaluate(subject)
    )


def emit_issue_check_outcome(
    title: str,
    *,
    issues: Sequence[str],
    rows: Sequence[tuple[str, Any]] = (),
    hint: str | None = None,
    issue_title: str = 'Issues',
    success_title: str | None = None,
    success_detail: str | None = None,
    failed: bool | None = None,
) -> int:
    """Emit a standard issue-list check outcome and return its command exit code."""
    return _emit_issue_outcome(
        title,
        issues=issues,
        rows=rows,
        hint=hint,
        issue_title=issue_title,
        success_title=success_title or title,
        success_detail=success_detail,
        failed=failed,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _emit_issue_outcome(
    title: str,
    *,
    issues: Sequence[str],
    rows: Sequence[tuple[str, Any]] = (),
    hint: str | None = None,
    issue_title: str = 'Issues',
    success_title: str,
    success_detail: str | None = None,
    failed: bool | None = None,
) -> int:
    if failed is None:
        failed = bool(issues)
    if failed:
        emit_check_failure_report(
            title,
            rows=rows,
            issues=issues,
            hint=hint,
            issue_title=issue_title,
        )
        return 1
    emit_check_success(success_title, detail=success_detail)
    return 0
