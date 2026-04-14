"""Data quality reports.

Responsibility: Aggregate check results into quality summaries.
Usage: Use to build data quality reports.
Boundary: Does not store reports or alert.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_core.diagnostics.validation import report

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DataQualityCheck',
    'run_quality_checks',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class DataQualityCheck:
    """Single data quality check definition.

    Attributes:
        name (str): Stable check identifier.
        predicate (Callable[[Any], bool]): Predicate used to validate data.
        message (str): Default failure message.
        code (Optional[str]): Optional issue code override.
        level (Optional[str]): Optional issue severity level.
        meta (Mapping[str, Any]): Additional issue metadata.
        path (Tuple[str, ...]): Path associated with validation failures.
    """

    name: str
    predicate: Callable[[Any], bool]
    message: str
    code: Optional[str] = None
    level: Optional[str] = None
    meta: Mapping[str, Any] = field(factory=dict)
    path: Tuple[str, ...] = field(factory=tuple)

    def _issue(
        self, message: Optional[str] = None, *, code: Optional[str] = None
    ) -> ValidationIssue:
        """Return a validation issue for the check.

        Args:
            message (Optional[str]): Optional issue message override.
            code (Optional[str]): Optional issue code override.

        Returns:
            ValidationIssue: Validation issue for the failed check.
        """
        return issue(
            message or self.message,
            code=code or self.code,
            path=self.path,
            meta=self.meta,
            level=self.level,
            key=self.name,
        )

    def evaluate(self, data: Any) -> ValidationReport:
        """Evaluate the predicate and return a validation report.

        Args:
            data (Any): Data payload to validate.

        Returns:
            ValidationReport: Validation report produced by the check.
        """
        try:
            ok = bool(self.predicate(data))
        except (AttributeError, KeyError, LookupError, RuntimeError, TypeError, ValueError) as exc:
            return report(self._issue(message=str(exc), code=self.code or exc.__class__.__name__))
        if ok:
            return report()
        return report(self._issue())


def run_quality_checks(data: Any, checks: Iterable[DataQualityCheck]) -> ValidationReport:
    """Run all checks and return a merged report.

    Args:
        data (Any): Data payload to validate.
        checks (Iterable[DataQualityCheck]): Checks to evaluate.

    Returns:
        ValidationReport: Merged validation report from all checks.
    """
    issues = []
    for check in checks:
        issues.extend(check.evaluate(data).issues)
    return ValidationReport(tuple(issues))
