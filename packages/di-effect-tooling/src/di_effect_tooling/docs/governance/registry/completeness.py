"""Documentation registry-completeness governance runtime.

Responsibility: validate required schema fields for every tracked registry entry.
Usage: imported by ``di_effect_tooling.docs.checks.commands.governance`` and focused package tests.
Boundary: registry-completeness validation plus report emission only; CLI parsing stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_foundation.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check
from di_effect_tooling.repo.docs.governance.registry.completeness import check_registry_completeness
from di_effect_tooling.repo.docs.governance.registry.completeness import (
    visible_registry_completeness_issues,
)

# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the registry-completeness workflow."""
    registry = Path(args.registry)
    violations = check_registry_completeness(registry)
    return emit_issue_check(
        'Registry completeness',
        registry,
        collect_issues=lambda _registry: visible_registry_completeness_issues(violations),
        rows=(('Registry', registry.as_posix()),),
        hint='add knowledge_class, authority, render, and portal to every registry entry',
    )
