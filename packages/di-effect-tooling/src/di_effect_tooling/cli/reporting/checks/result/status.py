"""Status check-result reporting adapter.

Responsibility: adapt status/detail/rows/issues results to the standard check terminal contract.
Usage: call from CLI surfaces whose runtime returns a ``StatusCheckResult``-compatible object.
Boundary: report orchestration and the shared status-result shape only; no scanning or CLI parsing.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.cli.reporting.checks.report import emit_check_failure_report
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_check_success

# ============================================================================
# Public API
# ============================================================================


@frozen
class StatusCheckResult:
    """Structured terminal result for checks with skip/pass/fail status."""

    status: str
    detail: str = ''
    rows: Tuple[Tuple[str, Any], ...] = field(factory=tuple, converter=tuple)
    issues: Tuple[str, ...] = field(factory=tuple, converter=tuple)


@frozen
class StatusCheck:
    """Declarative contract for checks that return a status result."""

    title: str
    evaluate: Callable[..., object]
    hint: Optional[str] = None
    issue_title: str = 'Issues'

    def run(self, *args: object, **kwargs: object) -> int:
        """Evaluate and emit this declared status check."""
        return emit_status_check_result(
            title=self.title,
            result=self.evaluate(*args, **kwargs),
            hint=self.hint,
            issue_title=self.issue_title,
        )


def run_status_check(
    title: str,
    evaluate: Callable[..., object],
    *args: object,
    hint: Optional[str] = None,
    issue_title: str = 'Issues',
    **kwargs: object,
) -> int:
    """Evaluate and emit one status-result check without local lifecycle glue."""
    return StatusCheck(
        title=title,
        evaluate=evaluate,
        hint=hint,
        issue_title=issue_title,
    ).run(*args, **kwargs)


def emit_status_check_result(
    *,
    title: str,
    result: object,
    hint: Optional[str] = None,
    issue_title: str = 'Issues',
) -> int:
    """Emit one status-check result and return its command exit code."""
    status = str(getattr(result, 'status', '') or '')
    detail = str(getattr(result, 'detail', '') or '')
    if status == 'skip':
        emit_check_skip(title, reason=detail)
        return 0
    if status == 'pass':
        emit_check_success(title, detail=detail)
        return 0
    emit_check_failure_report(
        title,
        rows=tuple(getattr(result, 'rows', ()) or ()),
        issues=tuple(getattr(result, 'issues', ()) or ()),
        hint=hint,
        issue_title=issue_title,
    )
    return 1
