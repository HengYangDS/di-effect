"""Documentation registry semantic-audit governance runtime.

Responsibility: expose repeatable DocOS semantic-audit findings as one governance check.
Usage: imported by ``di_effect_tooling.docs.checks.commands.governance``.
Boundary: check/report dispatch only; fact ownership stays in DocOS registry/reporting runtimes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check
from di_effect_tooling.docs.docos.reporting.semantic_audit import DEFAULT_GOVERNANCE
from di_effect_tooling.docs.docos.reporting.semantic_audit import DEFAULT_REGISTRY
from di_effect_tooling.docs.docos.reporting.semantic_audit import DEFAULT_REPORT
from di_effect_tooling.docs.docos.reporting.semantic_audit import generate_semantic_audit_report
from di_effect_tooling.docs.docos.reporting.semantic_audit import semantic_audit_issues
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the DocOS semantic-audit workflow."""
    root = repo_root()
    registry = Path(str(getattr(args, 'registry', DEFAULT_REGISTRY)))
    governance_config = Path(str(getattr(args, 'governance_config', DEFAULT_GOVERNANCE)))
    report = Path(str(getattr(args, 'report', DEFAULT_REPORT)))
    payload = generate_semantic_audit_report(
        root,
        registry_path=registry,
        governance_config=governance_config,
        output_path=report,
    )
    return emit_issue_check(
        'DocOS semantic audit',
        report,
        collect_issues=lambda _report: semantic_audit_issues(payload),
        rows=(('Report', report.as_posix()), ('Registry', registry.as_posix())),
        hint='route each finding to the listed source surface owner',
    )
