"""Tier dependency naming view over assembly dependency contracts.

Responsibility: Derive tier-dependency constants from the canonical assembly policy.
Usage: Import from transitional paths that still reference tier-dependency names.
Boundary: Constant derivation only; no policy loading, filesystem access, or runtime execution.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.assembly_dependency_contracts_policy import (
    ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES,
)
from di_effect_tooling.repo.assembly_dependency_contracts_policy import (
    ASSEMBLY_DEPENDENCY_CONTRACTS_CORE_FORBIDDEN_EXTERNAL_DEPS,
)
from di_effect_tooling.repo.assembly_dependency_contracts_policy import (
    ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_DEFAULT_PATH,
)
from di_effect_tooling.repo.assembly_dependency_contracts_policy import (
    ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_PATH,
)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TIER_DEPENDENCIES_CORE_FORBIDDEN_DEPS',
    'TIER_DEPENDENCIES_FOUNDATION_ALLOWED',
    'TIER_DEPENDENCIES_PLAN_CANDIDATES',
    'TIER_DEPENDENCIES_POLICY_DEFAULT_PATH',
    'TIER_DEPENDENCIES_POLICY_ENV',
    'TIER_DEPENDENCIES_POLICY_PATH',
    'TIER_DEPENDENCIES_TOKEN_MAP',
]

# ============================================================================
# Types and Constants
# ============================================================================

TIER_DEPENDENCIES_POLICY_ENV = 'DI_EFFECT_TIER_DEPENDENCIES_POLICY_PATH'
TIER_DEPENDENCIES_POLICY_DEFAULT_PATH = ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_DEFAULT_PATH
TIER_DEPENDENCIES_POLICY_PATH = ASSEMBLY_DEPENDENCY_CONTRACTS_POLICY_PATH
TIER_DEPENDENCIES_CORE_FORBIDDEN_DEPS = ASSEMBLY_DEPENDENCY_CONTRACTS_CORE_FORBIDDEN_EXTERNAL_DEPS
TIER_DEPENDENCIES_FOUNDATION_ALLOWED = ASSEMBLY_DEPENDENCY_ALLOWED_INTERNAL_DEPENDENCIES
TIER_DEPENDENCIES_PLAN_CANDIDATES = ()
TIER_DEPENDENCIES_TOKEN_MAP = {}
