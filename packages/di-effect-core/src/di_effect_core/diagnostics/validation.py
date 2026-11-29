"""Validation helpers for core runtime.

Responsibility: Provide validation primitives, decorators, and issue helpers so call sites stay
consistent.
Usage: Use to validate inputs and configs.
Boundary: No IO or side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Awaitable
from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from typing import Protocol
from typing import cast
from typing import overload

from attrs import field
from attrs import frozen

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.runtime.wrapping import wraps_async_or_sync

# ============================================================================
# Types and Constants
# ============================================================================

_Validator = Callable[[object], "ValidationReport"]

# ============================================================================
# Exceptions
# ============================================================================


@frozen
class ValidationReport(Exception):  # noqa: N818
    """Aggregate validation report."""

    issues: tuple["ValidationIssue", ...] = field(factory=tuple)

    @property
    def ok(self) -> bool:
        """Return True when no issues are present."""
        return len(self.issues) == 0

    def to_dict(self) -> dict:
        """Serialize the report into a dictionary payload."""
        return {
            "ok": self.ok,
            "issues": [issue.to_dict() for issue in self.issues],
        }

    def __attrs_post_init__(self) -> None:
        """Initialize the exception message after attrs construction."""
        Exception.__init__(self, f"ValidationReport({len(self.issues)} issues)")

    def merge(self, *reports: "ValidationReport") -> "ValidationReport":
        """Merge other reports into a new aggregated report."""
        items = list(self.issues)
        for report_item in reports:
            items.extend(report_item.issues)
        return ValidationReport(tuple(items))


# ============================================================================
# Protocols
# ============================================================================


class ValidatedDecorator(Protocol):
    """A decorator that keeps a function's parameters and returns its value as a Result.

    An async function keeps returning an awaitable, which resolves to the Result.
    """

    @overload
    def __call__[**P, T](
        self, func: Callable[P, Awaitable[T]], /
    ) -> Callable[P, Awaitable[Result[ValidationReport, T]]]: ...

    @overload
    def __call__[**P, T](
        self, func: Callable[P, T], /
    ) -> Callable[P, Result[ValidationReport, T]]: ...


# ============================================================================
# Public API
# ============================================================================


@frozen
class ValidationIssue:
    """Single validation issue."""

    message: str
    code: str | None = None
    path: tuple[str, ...] = field(factory=tuple)
    meta: Mapping[str, object] = field(factory=dict)
    level: str | None = None
    key: str | None = None

    def to_dict(self) -> dict:
        """Serialize the issue into a dictionary payload."""
        return {
            "message": self.message,
            "code": self.code,
            "path": list(self.path),
            "meta": dict(self.meta),
            "level": self.level,
            "key": self.key,
        }


def issue(
    message: str,
    *,
    code: str | None = None,
    path: Sequence[str] | None = None,
    meta: Mapping[str, object] | None = None,
    level: str | None = None,
    key: str | None = None,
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
    checks: Iterable[tuple[bool, ValidationIssue]],
) -> ValidationReport:
    """Collect all failed validations into a report."""
    items = [issue_item for ok, issue_item in checks if not ok]
    return ValidationReport(tuple(items))


def validated(validator: _Validator) -> ValidatedDecorator:
    """Wrap a function and return Result based on validator output."""

    def decorator(func: Callable[..., object]) -> Callable[..., object]:
        async def async_handler(
            *args: object, **kwargs: object
        ) -> Result[ValidationReport, object]:
            async_func = cast("Callable[..., Awaitable[object]]", func)
            return _checked(validator, await async_func(*args, **kwargs))

        def sync_handler(*args: object, **kwargs: object) -> Result[ValidationReport, object]:
            return _checked(validator, func(*args, **kwargs))

        return wraps_async_or_sync(
            func,
            async_handler=async_handler,
            sync_handler=sync_handler,
            feature="core.validation.validated",
        )

    return cast("ValidatedDecorator", decorator)


# ============================================================================
# Private Helpers
# ============================================================================


def _checked(validator: _Validator, value: object) -> Result[ValidationReport, object]:
    """Return the value as Success when the validator passes it, else its report as Failure."""
    report_item = validator(value)
    if report_item.ok:
        return Success(value)
    return Failure(report_item)
