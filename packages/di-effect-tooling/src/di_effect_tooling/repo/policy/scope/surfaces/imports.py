"""Import-contract policy scope surfaces.

Responsibility: declare repo-relative surface paths for public-import, import-style, module-dependency, and package-import-contract full-scan scope.
Usage: import from scope target-selection helpers.
Boundary: path contracts only; no filesystem inspection or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import FrozenSet

from di_effect_tooling.repo.module.dependency_policy import MODULE_DEPENDENCY_CONTRACTS_POLICY_PATH
from di_effect_tooling.repo.policy.contracts.dependencies.assembly import (
    ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_PATH,
)
from di_effect_tooling.repo.policy.contracts.imports.public.loading.settings import (
    PUBLIC_IMPORT_CONTRACTS_POLICY_DEFAULT_PATH,
)

# ============================================================================
# Types and Constants
# ============================================================================

_PUBLIC_IMPORT_CONTRACTS_POLICY_PATH = PUBLIC_IMPORT_CONTRACTS_POLICY_DEFAULT_PATH.as_posix()
PUBLIC_IMPORT_CONTRACTS_FULL_SCAN_PATHS: FrozenSet[str] = frozenset(
    {
        _PUBLIC_IMPORT_CONTRACTS_POLICY_PATH,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/contracts/imports/public/loading/contracts.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/imports/public.py',
    }
)
IMPORT_STYLE_FULL_SCAN_PATHS: FrozenSet[str] = frozenset(
    {
        _PUBLIC_IMPORT_CONTRACTS_POLICY_PATH,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/contracts/imports/public/loading/contracts.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/imports/scanning.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/imports/style.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/imports/style.py',
    }
)
MODULE_DEPENDENCY_CONTRACTS_FULL_SCAN_PATHS: FrozenSet[str] = frozenset(
    {
        MODULE_DEPENDENCY_CONTRACTS_POLICY_PATH,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/module/dependency_policy.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/module/ownership.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/module/import_surface.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/dependencies/module_contracts.py',
    }
)
PACKAGE_IMPORT_CONTRACTS_FULL_SCAN_PATHS: FrozenSet[str] = frozenset(
    {
        ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_PATH,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/contracts/dependencies/assembly.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/boundaries/imports.py',
    }
)
