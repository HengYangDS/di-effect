"""Diagnostic issue-check primitives.

Responsibility: Evaluate message/validation issue collectors into structured check results.
Usage: Use from CLI, policy, or governance adapters that need a pure check evaluation kernel.
Boundary: Pure diagnostics only; no filesystem, CLI parsing, or report rendering.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Generic
from typing import Iterable
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_core.types import T

# ============================================================================
# Types and Constants
# ============================================================================

IssueRows = Tuple[Tuple[str, object], ...]
IssueCollector = Callable[[T], Iterable[object]]
IssueHintProvider = Callable[[T, Sequence[str]], Optional[str]]
RowsProvider = Callable[[T], Iterable[Tuple[str, object]]]

# ============================================================================
# Public API
# ============================================================================


@frozen
class IssueCheckResult:
    """Structured result for one diagnostic issue check."""

    title: str
    report: ValidationReport
    rows: IssueRows = field(factory=tuple)
    hint: Optional[str] = None
    issue_title: str = 'Issues'
    success_title: Optional[str] = None
    success_detail: Optional[str] = None

    @property
    def ok(self) -> bool:
        """Return whether the check produced no issues."""
        return self.report.ok

    @property
    def messages(self) -> Tuple[str, ...]:
        """Return issue messages for rendering adapters."""
        return tuple(item.message for item in self.report.issues)


@frozen
class IssueCheck(Generic[T]):
    """Pure diagnostic check declaration."""

    title: str
    collect_issues: IssueCollector[T]
    rows: IssueRows = field(factory=tuple)
    rows_provider: Optional[RowsProvider[T]] = None
    hint: Optional[str] = None
    hint_provider: Optional[IssueHintProvider[T]] = None
    issue_title: str = 'Issues'
    success_title: Optional[str] = None
    success_detail: Optional[str] = None

    def evaluate(self, subject: T) -> IssueCheckResult:
        """Evaluate this check against one subject."""
        rows = tuple(self.rows_provider(subject)) if self.rows_provider is not None else self.rows
        issues = tuple(_coerce_issue(item) for item in self.collect_issues(subject))
        messages = tuple(item.message for item in issues)
        hint = self.hint
        if messages and self.hint_provider is not None:
            hint = self.hint_provider(subject, messages)
        return IssueCheckResult(
            title=self.title,
            report=ValidationReport(issues),
            rows=rows,
            hint=hint,
            issue_title=self.issue_title,
            success_title=self.success_title,
            success_detail=self.success_detail,
        )


def visible_issue_messages(
    issues: Sequence[object],
    *,
    limit: int = 20,
) -> Tuple[str, ...]:
    """Return bounded diagnostic messages with a deterministic overflow marker."""
    messages = tuple(str(item) for item in issues)
    if len(messages) <= limit:
        return messages
    return (*messages[:limit], f'... and {len(messages) - limit} more')


# ============================================================================
# Private Helpers
# ============================================================================


def _coerce_issue(item: object) -> ValidationIssue:
    """Coerce string-like collector output into a ValidationIssue."""
    if isinstance(item, ValidationIssue):
        return item
    return issue(str(item))
