"""Data-quality check definitions and evaluator.

Responsibility: define reusable data-quality checks and aggregate validation reports.
Usage: use to model and evaluate canonical data-quality checks.
Boundary: does not store reports, trigger alerts, or call external engines.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_core.diagnostics.validation import report

# ============================================================================
# Public API
# ============================================================================


@frozen
class DataQualityCheck:
    """Single data quality check definition."""

    name: str
    predicate: Callable[[object], bool]
    message: str
    code: Optional[str] = None
    level: Optional[str] = None
    meta: Mapping[str, object] = field(factory=dict)
    path: Tuple[str, ...] = field(factory=tuple)

    def _issue(
        self, message: Optional[str] = None, *, code: Optional[str] = None
    ) -> ValidationIssue:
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
