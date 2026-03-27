"""Layered defaults naming view over action profile contracts.

Responsibility: Derive layered-default constants from the canonical action-profile policy.
Usage: Import from transitional paths that still reference layered-default names.
Boundary: Constant derivation only; no policy loading, filesystem access, or runtime execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple
from typing import cast

from di_effect_tooling.repo.action_profile_contracts_policy import ACTION_PROFILE_CONTRACT_ROWS
from di_effect_tooling.repo.action_profile_contracts_policy import (
    ACTION_PROFILE_CONTRACTS_FORBIDDEN_CONSTANT_PREFIXES,
)
from di_effect_tooling.repo.action_profile_contracts_policy import (
    ACTION_PROFILE_CONTRACTS_LOADER_FUNCTION,
)
from di_effect_tooling.repo.action_profile_contracts_policy import (
    ACTION_PROFILE_CONTRACTS_LOADER_MODULE,
)
from di_effect_tooling.repo.action_profile_contracts_policy import (
    ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE,
)
from di_effect_tooling.repo.action_profile_contracts_policy import (
    ACTION_PROFILE_CONTRACTS_POLICY_DEFAULT_PATH,
)
from di_effect_tooling.repo.action_profile_contracts_policy import (
    ACTION_PROFILE_CONTRACTS_POLICY_PATH,
)
from di_effect_tooling.repo.action_profile_contracts_policy import ActionProfileContract

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'LAYERED_DEFAULTS_FORBIDDEN_CONSTANT_PREFIXES',
    'LAYERED_DEFAULTS_LOADER_FUNCTION',
    'LAYERED_DEFAULTS_LOADER_MODULE',
    'LAYERED_DEFAULTS_LOADER_PACKAGE',
    'LAYERED_DEFAULTS_POLICY_DEFAULT_PATH',
    'LAYERED_DEFAULTS_POLICY_ENV',
    'LAYERED_DEFAULTS_POLICY_PATH',
    'LAYERED_DEFAULTS_PROFILE_ROWS',
]

# ============================================================================
# Types and Constants
# ============================================================================

LAYERED_DEFAULTS_POLICY_ENV = 'DI_EFFECT_LAYERED_DEFAULTS_POLICY_PATH'
LAYERED_DEFAULTS_POLICY_DEFAULT_PATH = ACTION_PROFILE_CONTRACTS_POLICY_DEFAULT_PATH
LAYERED_DEFAULTS_POLICY_PATH = ACTION_PROFILE_CONTRACTS_POLICY_PATH
LAYERED_DEFAULTS_LOADER_MODULE = ACTION_PROFILE_CONTRACTS_LOADER_MODULE
LAYERED_DEFAULTS_LOADER_FUNCTION = ACTION_PROFILE_CONTRACTS_LOADER_FUNCTION
LAYERED_DEFAULTS_LOADER_PACKAGE = ACTION_PROFILE_CONTRACTS_LOADER_PACKAGE
LAYERED_DEFAULTS_FORBIDDEN_CONSTANT_PREFIXES = ACTION_PROFILE_CONTRACTS_FORBIDDEN_CONSTANT_PREFIXES
LAYERED_DEFAULTS_PROFILE_ROWS = tuple(
    (row.script, row.env_key, row.repo_profile, row.pkgdata_rel)
    for row in cast(Tuple[ActionProfileContract, ...], ACTION_PROFILE_CONTRACT_ROWS)
)
