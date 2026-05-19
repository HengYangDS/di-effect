"""Documentation registry-validation governance runtime.

Responsibility: validate registry coverage and consistency for governed documents.
Usage: imported by ``di_effect_tooling.docs.checks.commands.governance`` and focused package tests.
Boundary: registry validation plus report emission only; CLI parsing stays in the family command surface.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check
from di_effect_tooling.repo.docs.governance.registry.validation import RegistryValidationUsageError
from di_effect_tooling.repo.docs.governance.registry.validation import validate_registry
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import path_sequence

# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the registry-validation workflow."""
    try:
        errors = validate_registry(
            args.root,
            args.registry,
            paths=path_sequence(args.paths) or None,
            repo=repo_root(),
        )
    except RegistryValidationUsageError as exc:
        emit_check_error('REGISTRY validation', reason=str(exc))
        return 2

    return emit_issue_check(
        'REGISTRY validation',
        args,
        collect_issues=lambda _args: errors,
    )
