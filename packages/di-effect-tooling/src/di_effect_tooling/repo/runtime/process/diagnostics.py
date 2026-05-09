"""Shared diagnostic-report kernels.

Responsibility: normalize diagnostic report outcomes, optional JSON persistence, and exit-code derivation.
Usage: build payloads in caller modules, then resolve or write one `DiagnosticReport`.
Boundary: generic report-outcome mechanics only; domain-specific diagnostics stay in caller modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.process.json_report import write_json_report

# ============================================================================
# Public API
# ============================================================================


@frozen
class DiagnosticReport:
    """Normalized outcome for one diagnostic report payload."""

    payload: Dict[str, object]
    status: str
    issue_count: int
    exit_code: int
    output_path: Optional[Path] = None


def resolve_diagnostic_report(
    payload: Mapping[str, object],
    *,
    issues: Sequence[object],
    ok_status: str = 'pass',
    blocked_status: str = 'blocked',
    output_path: Optional[Path] = None,
) -> DiagnosticReport:
    """Resolve one normalized diagnostic report result."""
    issue_count = len(list(issues))
    return DiagnosticReport(
        payload=dict(payload),
        status=ok_status if issue_count == 0 else blocked_status,
        issue_count=issue_count,
        exit_code=0 if issue_count == 0 else 1,
        output_path=output_path,
    )


def write_diagnostic_report(
    *,
    root: Path,
    output_json: str,
    payload: Mapping[str, object],
    issues: Sequence[object],
    ok_status: str = 'pass',
    blocked_status: str = 'blocked',
) -> DiagnosticReport:
    """Persist one diagnostic report payload when configured and return its normalized outcome."""
    report = resolve_diagnostic_report(
        payload,
        issues=issues,
        ok_status=ok_status,
        blocked_status=blocked_status,
    )
    output_path = None
    output_json = str(output_json or '').strip()
    if output_json:
        output_path = write_json_report(
            root=root,
            output_json=output_json,
            payload=report.payload,
            status=report.status,
            exit_code=report.exit_code,
        )
        output_path = output_path.output_path
    return resolve_diagnostic_report(
        report.payload,
        issues=issues,
        ok_status=ok_status,
        blocked_status=blocked_status,
        output_path=output_path,
    )
