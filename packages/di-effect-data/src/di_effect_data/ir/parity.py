"""Parity harness for comparing runner results.

Responsibility: verify result equality between legacy and IR-first execution.
Usage: call from tests or quality gates.
Boundary: result comparison and auditing only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Any
from typing import Dict
from typing import List

import di_effect_compat.attrs as attrs  # noqa: PLR0402

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ParityHarness',
    'ParityIssue',
]

# ============================================================================
# Models
# ============================================================================


@attrs.frozen(slots=True)
class ParityIssue:
    """Represents a discrepancy between legacy and IR-first results.

    Attributes:
        step_id (str): ID of the mismatched pipeline step.
        legacy_val (Any): Result from the legacy runner.
        ir_val (Any): Result from the IR-first runner.
        reason (str): Description of the mismatch.
    """

    step_id: str
    legacy_val: Any
    ir_val: Any
    reason: str

    def __repr__(self) -> str:
        """Return a string representation of the parity issue.

        Returns:
            str: String representation of the parity issue.
        """
        return f'ParityIssue(step={self.step_id}, reason={self.reason})'


class ParityHarness:
    """Harness for verifying execution parity."""

    def compare_results(
        self, legacy_results: Dict[str, Any], ir_results: Dict[str, Any]
    ) -> List[ParityIssue]:
        """Compare two result sets and return issues.

        Args:
            legacy_results (Dict[str, Any]): Results from legacy runner.
            ir_results (Dict[str, Any]): Results from IR-first runner.

        Returns:
            List[ParityIssue]: List of identified discrepancies.
        """
        issues = []
        all_steps = set(legacy_results.keys()) | set(ir_results.keys())

        for step_id in sorted(all_steps):
            if step_id not in legacy_results:
                issues.append(ParityIssue(step_id, None, ir_results[step_id], 'Missing in legacy'))
                continue
            if step_id not in ir_results:
                issues.append(ParityIssue(step_id, legacy_results[step_id], None, 'Missing in IR'))
                continue

            l_val = legacy_results[step_id]
            i_val = ir_results[step_id]

            if l_val != i_val:
                issues.append(ParityIssue(step_id, l_val, i_val, 'Value mismatch'))

        return issues

    def report(self, issues: List[ParityIssue]) -> int:
        """Report issues to stdout and return count.

        Args:
            issues (List[ParityIssue]): Discrepancies to report.

        Returns:
            int: Number of discrepancies found.
        """
        if not issues:
            sys.stdout.write('PARITY OK: Legacy and IR-first results are identical.\n')
            return 0

        sys.stdout.write(f'PARITY FAILED: Found {len(issues)} discrepancies.\n')
        for issue in issues:
            sys.stdout.write(f"  - Step '{issue.step_id}': {issue.reason}\n")
            sys.stdout.write(f'    Legacy: {issue.legacy_val}\n')
            sys.stdout.write(f'    IR:     {issue.ir_val}\n')
        return len(issues)
