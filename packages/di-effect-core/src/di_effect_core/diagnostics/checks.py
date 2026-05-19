"""Diagnostic issue-check primitives.

Responsibility: Evaluate message/validation issue collectors into structured check results.
Usage: Use from CLI, policy, or governance adapters that need a pure check evaluation kernel.
Boundary: Pure diagnostics only; no filesystem, CLI parsing, or report rendering.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Sequence

from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

IssueRows = tuple[tuple[str, object], ...]
type IssueCollector[T] = Callable[[T], Iterable[object]]
type IssueHintProvider[T] = Callable[[T, Sequence[str]], str | None]
type RowsProvider[T] = Callable[[T], Iterable[tuple[str, object]]]

# ============================================================================
# Public API
# ============================================================================


@frozen
class IssueCheckResult:
    """Structured result for one diagnostic issue check."""

    title: str
    report: ValidationReport
    rows: IssueRows = field(factory=tuple)
    hint: str | None = None
    issue_title: str = 'Issues'
    success_title: str | None = None
    success_detail: str | None = None

    @property
    def ok(self) -> bool:
        """Return whether the check produced no issues."""
        return self.report.ok

    @property
    def messages(self) -> tuple[str, ...]:
        """Return issue messages for rendering adapters."""
        return tuple(item.message for item in self.report.issues)


@frozen
class IssueCheck[T]:
    """Pure diagnostic check declaration."""

    title: str
    collect_issues: IssueCollector[T]
    rows: IssueRows = field(factory=tuple)
    rows_provider: RowsProvider[T] | None = None
    hint: str | None = None
    hint_provider: IssueHintProvider[T] | None = None
    issue_title: str = 'Issues'
    success_title: str | None = None
    success_detail: str | None = None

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
) -> tuple[str, ...]:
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
