"""Tooling core-authority policy constants."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

TOOLING_CORE_AUTHORITY_POLICY_ENV = 'DI_EFFECT_TOOLING_CORE_AUTHORITY_POLICY_PATH'
TOOLING_CORE_AUTHORITY_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/tooling_core_authority.toml'
)
TOOLING_CORE_AUTHORITY_POLICY_PATH = TOOLING_CORE_AUTHORITY_POLICY_DEFAULT_PATH.as_posix()
_DISCOVERY_ROOT_ONLY = 'root_only'
_DISCOVERY_CHILD_LANES = 'child_lanes'
_VALID_DISCOVERY_MODES = frozenset({_DISCOVERY_ROOT_ONLY, _DISCOVERY_CHILD_LANES})
_STATUS_MIGRATION_INVENTORY = 'migration_inventory'
_STATUS_CONVERGED = 'converged'
_VALID_LANE_STATUSES = frozenset({_STATUS_MIGRATION_INVENTORY, _STATUS_CONVERGED})
