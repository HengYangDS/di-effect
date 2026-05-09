"""Package import-contract results.

Responsibility: define stable result shapes for package import-contract evaluation.
Usage: import from import-contract evaluation, rendering, and CLI tests.
Boundary: result records only; no repository walking or dependency inference.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class PackageImportContractFinding:
    """One package import-contract result."""

    package_name: str
    missing: Tuple[str, ...]
    unexpected: Tuple[str, ...]
    unused: Tuple[str, ...]
    missing_contract: bool


@frozen
class PackageImportContractSummary:
    """Aggregated package import-contract results for one scan."""

    missing_contracts: Tuple[str, ...]
    violations: Tuple[PackageImportContractFinding, ...]
    unused_dependencies: Tuple[Tuple[str, Tuple[str, ...]], ...]
