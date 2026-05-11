"""Parity harness for comparing runner results.

Responsibility: Verify result equality between baseline and IR-first execution.
Usage: Call from tests or quality gates.
Boundary: Result comparison and reporting only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Any
from typing import Dict
from typing import List

import di_effect_compat.runtime.attrs as attrs

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen(slots=True)
class ParityIssue:
    """One discrepancy between baseline and IR-first results."""

    step_id: str
    baseline_val: Any
    ir_val: Any
    reason: str


class ParityHarness:
    """Compare result sets and report parity drift."""

    def compare_results(
        self, baseline_results: Dict[str, Any], ir_results: Dict[str, Any]
    ) -> List[ParityIssue]:
        """Compare two result sets and return issues."""
        issues: List[ParityIssue] = []
        all_steps = set(baseline_results.keys()) | set(ir_results.keys())

        for step_id in sorted(all_steps):
            if step_id not in baseline_results:
                issues.append(
                    ParityIssue(step_id, None, ir_results[step_id], 'Missing in baseline')
                )
                continue
            if step_id not in ir_results:
                issues.append(
                    ParityIssue(step_id, baseline_results[step_id], None, 'Missing in IR')
                )
                continue

            baseline_value = baseline_results[step_id]
            ir_value = ir_results[step_id]
            if baseline_value != ir_value:
                issues.append(ParityIssue(step_id, baseline_value, ir_value, 'Value mismatch'))

        return issues

    def report(self, issues: List[ParityIssue]) -> int:
        """Report issues to stdout and return the discrepancy count."""
        if not issues:
            sys.stdout.write('PARITY OK: Baseline and IR-first results are identical.\n')
            return 0

        sys.stdout.write(f'PARITY FAILED: Found {len(issues)} discrepancies.\n')
        for issue in issues:
            sys.stdout.write(f"  - Step '{issue.step_id}': {issue.reason}\n")
            sys.stdout.write(f'    Baseline: {issue.baseline_val}\n')
            sys.stdout.write(f'    IR:     {issue.ir_val}\n')
        return len(issues)
