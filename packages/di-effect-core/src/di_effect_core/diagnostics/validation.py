"""Validation helpers for core runtime.

Responsibility: Provide validation primitives, decorators, and issue helpers so call sites stay consistent.
Usage: Use to validate inputs and configs.
Boundary: No IO or side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Awaitable
from typing import Callable
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.runtime.wrapping import wraps_async_or_sync

# ============================================================================
# Types and Constants
# ============================================================================

_Validator = Callable[[object], 'ValidationReport']

# ============================================================================
# Exceptions
# ============================================================================


@frozen
class ValidationReport(Exception):  # noqa: N818
    """Aggregate validation report."""

    issues: Tuple['ValidationIssue', ...] = field(factory=tuple)

    @property
    def ok(self) -> bool:
        """Return True when no issues are present."""
        return len(self.issues) == 0

    def to_dict(self) -> dict:
        """Serialize the report into a dictionary payload."""
        return {
            'ok': self.ok,
            'issues': [issue.to_dict() for issue in self.issues],
        }

    def __attrs_post_init__(self) -> None:
        """Initialize the exception message after attrs construction."""
        Exception.__init__(self, f'ValidationReport({len(self.issues)} issues)')

    def merge(self, *reports: 'ValidationReport') -> 'ValidationReport':
        """Merge other reports into a new aggregated report."""
        items = list(self.issues)
        for report_item in reports:
            items.extend(report_item.issues)
        return ValidationReport(tuple(items))


# ============================================================================
# Public API
# ============================================================================


@frozen
class ValidationIssue:
    """Single validation issue."""

    message: str
    code: Optional[str] = None
    path: Tuple[str, ...] = field(factory=tuple)
    meta: Mapping[str, object] = field(factory=dict)
    level: Optional[str] = None
    key: Optional[str] = None

    def to_dict(self) -> dict:
        """Serialize the issue into a dictionary payload."""
        return {
            'message': self.message,
            'code': self.code,
            'path': list(self.path),
            'meta': dict(self.meta),
            'level': self.level,
            'key': self.key,
        }


def issue(
    message: str,
    *,
    code: Optional[str] = None,
    path: Optional[Sequence[str]] = None,
    meta: Optional[Mapping[str, object]] = None,
    level: Optional[str] = None,
    key: Optional[str] = None,
) -> ValidationIssue:
    """Build a ValidationIssue with optional metadata."""
    return ValidationIssue(
        message=message,
        code=code,
        path=tuple(path or ()),
        meta=dict(meta or {}),
        level=level,
        key=key,
    )


def report(*issues: ValidationIssue) -> ValidationReport:
    """Create a ValidationReport from issues."""
    return ValidationReport(tuple(issues))


def validate(predicate: bool, issue_item: ValidationIssue) -> Result[ValidationReport, None]:
    """Return a Result that fails with a report when predicate is false."""
    if predicate:
        return Success(None)
    return Failure(ValidationReport((issue_item,)))


def validate_all(
    checks: Iterable[Tuple[bool, ValidationIssue]],
) -> ValidationReport:
    """Collect all failed validations into a report."""
    items = [issue_item for ok, issue_item in checks if not ok]
    return ValidationReport(tuple(items))


def validated(
    validator: _Validator,
) -> Callable[[Callable[..., object]], Callable[..., Result[ValidationReport, object]]]:
    """Wrap a function and return Result based on validator output."""

    def decorator(func: Callable[..., object]) -> Callable[..., Result[ValidationReport, object]]:
        async def async_handler(
            *args: object, **kwargs: object
        ) -> Result[ValidationReport, object]:
            async_func = cast(Callable[..., Awaitable[object]], func)
            value = await async_func(*args, **kwargs)
            report_item = validator(value)
            if report_item.ok:
                return Success(value)
            return Failure(report_item)

        def sync_handler(*args: object, **kwargs: object) -> Result[ValidationReport, object]:
            value = func(*args, **kwargs)
            report_item = validator(value)
            if report_item.ok:
                return Success(value)
            return Failure(report_item)

        return cast(
            Callable[..., Result[ValidationReport, object]],
            wraps_async_or_sync(
                func,
                async_handler=async_handler,
                sync_handler=sync_handler,
                feature='core.validation.validated',
            ),
        )

    return decorator
