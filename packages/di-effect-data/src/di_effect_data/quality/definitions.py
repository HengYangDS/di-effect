"""Data-quality check definitions and evaluator.

Responsibility: define reusable data-quality checks and aggregate validation reports.
Usage: use to model and evaluate canonical data-quality checks.
Boundary: does not store reports, trigger alerts, or call external engines.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Mapping

from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_core.diagnostics.validation import report
from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class DataQualityCheck:
    """Single data quality check definition."""

    name: str
    predicate: Callable[[object], bool]
    message: str
    code: str | None = None
    level: str | None = None
    meta: Mapping[str, object] = field(factory=dict)
    path: tuple[str, ...] = field(factory=tuple)

    def _issue(self, message: str | None = None, *, code: str | None = None) -> ValidationIssue:
        """Return a validation issue for the check."""
        return issue(
            message or self.message,
            code=code or self.code,
            path=self.path,
            meta=self.meta,
            level=self.level,
            key=self.name,
        )

    def evaluate(self, data: object) -> ValidationReport:
        """Evaluate the predicate and return a validation report."""
        try:
            ok = bool(self.predicate(data))
        except (AttributeError, KeyError, LookupError, RuntimeError, TypeError, ValueError) as exc:
            return report(self._issue(message=str(exc), code=self.code or exc.__class__.__name__))
        if ok:
            return report()
        return report(self._issue())


def run_quality_checks(data: object, checks: Iterable[DataQualityCheck]) -> ValidationReport:
    """Run all checks and return a merged report."""
    issues = []
    for check in checks:
        issues.extend(check.evaluate(data).issues)
    return ValidationReport(tuple(issues))
