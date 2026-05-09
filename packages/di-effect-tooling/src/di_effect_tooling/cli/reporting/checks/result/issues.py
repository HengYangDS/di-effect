"""Issue-sequence check-result reporting adapter.

Responsibility: adapt issue-bearing result objects to the standard check terminal contract.
Usage: call from CLI surfaces whose runtime result exposes ``issues`` and optional ``scope_notice``.
Boundary: report orchestration only; no scanning, scope resolution, or CLI parsing.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Iterable
from typing import Optional
from typing import Sequence
from typing import Tuple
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
    hint: Optional[str] = None,
    rows: Sequence[Tuple[str, Any]] = (),
    issue_title: str = 'Issues',
    success_detail: Optional[str] = None,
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


def emit_issue_check(
    title: str,
    subject: TSubject,
    *,
    collect_issues: Callable[[TSubject], Iterable[object]],
    rows: Sequence[Tuple[str, Any]] = (),
    rows_provider: Optional[Callable[[TSubject], Iterable[Tuple[str, Any]]]] = None,
    hint: Optional[str] = None,
    hint_provider: Optional[Callable[[TSubject, Sequence[str]], Optional[str]]] = None,
    issue_title: str = 'Issues',
    success_title: Optional[str] = None,
    success_detail: Optional[str] = None,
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
    rows: Sequence[Tuple[str, Any]] = (),
    hint: Optional[str] = None,
    issue_title: str = 'Issues',
    success_title: Optional[str] = None,
    success_detail: Optional[str] = None,
    failed: Optional[bool] = None,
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
    rows: Sequence[Tuple[str, Any]] = (),
    hint: Optional[str] = None,
    issue_title: str = 'Issues',
    success_title: str,
    success_detail: Optional[str] = None,
    failed: Optional[bool] = None,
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
