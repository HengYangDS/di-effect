"""Validation helpers for core runtime.

Responsibility: Provide validation primitives and issue helpers.
Usage: Use to validate inputs and configs.
Boundary: No IO or side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ValidationIssue',
    'ValidationReport',
    'issue',
    'report',
    'validate',
    'validate_all',
]

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class ValidationIssue:
    """Single validation issue."""

    message: str
    code: Optional[str] = None
    path: Tuple[str, ...] = field(factory=tuple)
    meta: Mapping[str, Any] = field(factory=dict)
    level: Optional[str] = None
    key: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            'message': self.message,
            'code': self.code,
            'path': list(self.path),
            'meta': dict(self.meta),
            'level': self.level,
            'key': self.key,
        }


# ============================================================================
# Exceptions
# ============================================================================


@frozen
class ValidationReport(Exception):  # noqa: N818
    """Aggregate validation report."""

    issues: Tuple[ValidationIssue, ...] = field(factory=tuple)

    @property
    def ok(self) -> bool:
        return len(self.issues) == 0

    def to_dict(self) -> dict:
        return {
            'ok': self.ok,
            'issues': [issue.to_dict() for issue in self.issues],
        }

    def __attrs_post_init__(self) -> None:
        Exception.__init__(self, 'ValidationReport({0} issues)'.format(len(self.issues)))

    def merge(self, *reports: 'ValidationReport') -> 'ValidationReport':
        items = list(self.issues)
        for report_item in reports:
            items.extend(report_item.issues)
        return ValidationReport(tuple(items))


# ============================================================================
# Public API
# ============================================================================


def issue(
    message: str,
    *,
    code: Optional[str] = None,
    path: Optional[Sequence[str]] = None,
    meta: Optional[Mapping[str, Any]] = None,
    level: Optional[str] = None,
    key: Optional[str] = None,
) -> ValidationIssue:
    """Create a validation issue."""
    return ValidationIssue(
        message=message,
        code=code,
        path=tuple(path or ()),
        meta=dict(meta or {}),
        level=level,
        key=key,
    )


def report(*issues: ValidationIssue) -> ValidationReport:
    """Create a report from issues."""
    return ValidationReport(tuple(issues))


def validate(predicate: bool, issue_item: ValidationIssue) -> Result[ValidationReport, None]:
    """Return a Result based on a predicate."""
    if predicate:
        return Success(None)
    return Failure(ValidationReport((issue_item,)))


def validate_all(
    checks: Iterable[Tuple[bool, ValidationIssue]],
) -> ValidationReport:
    """Collect all failed validations into a report."""
    items = [issue_item for ok, issue_item in checks if not ok]
    return ValidationReport(tuple(items))
