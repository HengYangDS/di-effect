"""Package import-contract issue rendering helpers.

Responsibility: flatten import-contract results into stable CLI-facing issue text.
Usage: import from package-owned CLI surfaces.
Boundary: text rendering only; no repository scanning or dependency inference.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.package.boundaries.imports.results import PackageImportContractFinding

# ============================================================================
# Public API
# ============================================================================


def missing_contract_issues(missing_contracts: Sequence[str]) -> List[str]:
    """Return failure issues for missing assembly dependency contract rows."""
    return [
        f'missing assembly dependency contract row: {package_name}'
        for package_name in sorted(missing_contracts)
    ]


def violation_issues(violations: Sequence[PackageImportContractFinding]) -> List[str]:
    """Return flattened failure issues for package import-contract violations."""
    issues: List[str] = []
    for finding in violations:
        if finding.missing:
            issues.append(
                '{}: missing declarations: {}'.format(
                    finding.package_name,
                    ', '.join(finding.missing),
                )
            )
        if finding.unexpected:
            issues.append(
                '{}: imported packages not allowed by assembly dependency contracts: {}'.format(
                    finding.package_name,
                    ', '.join(finding.unexpected),
                )
            )
    return issues


def unused_dependency_notice(
    unused_dependencies: Sequence[Tuple[str, Sequence[str]]],
) -> Optional[str]:
    """Return one compact notice for unused declared internal dependencies."""
    if not unused_dependencies:
        return None
    items = [
        '{} -> {}'.format(package_name, ', '.join(unused))
        for package_name, unused in unused_dependencies
    ]
    return 'unused declared internal dependencies: {}'.format('; '.join(items))
