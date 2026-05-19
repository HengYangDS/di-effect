"""Package import-contract results.

Responsibility: define stable result shapes for package import-contract evaluation.
Usage: import from import-contract evaluation, rendering, and CLI tests.
Boundary: result records only; no repository walking or dependency inference.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class PackageImportContractFinding:
    """One package import-contract result."""

    package_name: str
    missing: tuple[str, ...]
    unexpected: tuple[str, ...]
    unused: tuple[str, ...]
    missing_contract: bool


@frozen
class PackageImportContractSummary:
    """Aggregated package import-contract results for one scan."""

    missing_contracts: tuple[str, ...]
    violations: tuple[PackageImportContractFinding, ...]
    unused_dependencies: tuple[tuple[str, tuple[str, ...]], ...]
