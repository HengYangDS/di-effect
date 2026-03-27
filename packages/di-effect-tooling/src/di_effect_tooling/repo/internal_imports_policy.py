"""Internal-import naming view over import boundary contracts.

Responsibility: Derive internal-import constants from the canonical policy module.
Usage: Import from transitional read paths that still expect internal-import policy names.
Boundary: Constant derivation only; no policy loading, filesystem access, or runtime execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple
from typing import cast

from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX,
)
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_CONTRACTS_POLICY_DEFAULT_PATH,
)
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_CONTRACTS_POLICY_ENV,
)
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES,
)
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES,
)
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES,
)
from di_effect_tooling.repo.import_boundary_contracts_policy import IMPORT_BOUNDARY_SCAN_ROOTS
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS,
)
from di_effect_tooling.repo.import_boundary_contracts_policy import (
    ImportBoundarySourceScopeContract,
)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'INTERNAL_IMPORTS_ALLOWED_LAYER_IMPORTS',
    'INTERNAL_IMPORTS_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES',
    'INTERNAL_IMPORTS_LAYER4_INTERNAL_PREFIXES',
    'INTERNAL_IMPORTS_LAYERING_ALLOWED_PATH_PREFIXES',
    'INTERNAL_IMPORTS_LAYER_MATRIX_ENABLED',
    'INTERNAL_IMPORTS_PACKAGE_LAYERS',
    'INTERNAL_IMPORTS_PATH_LAYERS',
    'INTERNAL_IMPORTS_PATH_ALLOWED_PACKAGES',
    'INTERNAL_IMPORTS_POLICY_DEFAULT_PATH',
    'INTERNAL_IMPORTS_POLICY_ENV',
    'INTERNAL_IMPORTS_POLICY_PATH',
    'INTERNAL_IMPORTS_SCAN_ROOTS',
]

# ============================================================================
# Types and Constants
# ============================================================================

INTERNAL_IMPORTS_POLICY_ENV = IMPORT_BOUNDARY_CONTRACTS_POLICY_ENV
INTERNAL_IMPORTS_POLICY_DEFAULT_PATH = IMPORT_BOUNDARY_CONTRACTS_POLICY_DEFAULT_PATH
INTERNAL_IMPORTS_POLICY_PATH = INTERNAL_IMPORTS_POLICY_DEFAULT_PATH.as_posix()
INTERNAL_IMPORTS_SCAN_ROOTS = IMPORT_BOUNDARY_SCAN_ROOTS
INTERNAL_IMPORTS_LAYERING_ALLOWED_PATH_PREFIXES = (
    IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES
)
INTERNAL_IMPORTS_LAYER4_INTERNAL_PREFIXES = IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES
INTERNAL_IMPORTS_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES = (
    IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES
)
INTERNAL_IMPORTS_LAYER_MATRIX_ENABLED = False
INTERNAL_IMPORTS_PACKAGE_LAYERS = {}
INTERNAL_IMPORTS_PATH_LAYERS = {
    row.path_prefix: row.source_scope_id
    for row in cast(
        Tuple[ImportBoundarySourceScopeContract, ...],
        IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS,
    )
}
INTERNAL_IMPORTS_ALLOWED_LAYER_IMPORTS = {}
INTERNAL_IMPORTS_PATH_ALLOWED_PACKAGES = IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX
