"""Backward-compatible aliases for capability-local OpenSpec profiles.

Responsibility: Preserve legacy import paths while capability-local profiles become canonical.
Usage: Import from older callers that still reference registry helpers.
Boundary: Delegate to `openspec_capability_profiles` without adding new behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.openspec_capability_profiles import OPENSPEC_CAPABILITY_PROFILES_GLOB
from di_effect_tooling.repo.openspec_capability_profiles import CapabilityProfile
from di_effect_tooling.repo.openspec_capability_profiles import capability_alias_map
from di_effect_tooling.repo.openspec_capability_profiles import live_capability_dirs
from di_effect_tooling.repo.openspec_capability_profiles import load_capability_families
from di_effect_tooling.repo.openspec_capability_profiles import load_openspec_capability_profiles
from di_effect_tooling.repo.openspec_capability_profiles import validate_capability_profiles

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CapabilityRegistryEntry',
    'OPENSPEC_CAPABILITY_REGISTRY_DEFAULT_PATH',
    'OPENSPEC_CAPABILITY_REGISTRY_ENV',
    'OPENSPEC_CAPABILITY_REGISTRY_PATH',
    'capability_alias_map',
    'live_capability_dirs',
    'load_capability_families',
    'load_openspec_capability_registry',
    'validate_capability_registry',
]

# ============================================================================
# Types and Constants
# ============================================================================

CapabilityRegistryEntry = CapabilityProfile
OPENSPEC_CAPABILITY_REGISTRY_ENV = 'DI_EFFECT_OPENSPEC_CAPABILITY_REGISTRY_PATH'
OPENSPEC_CAPABILITY_REGISTRY_DEFAULT_PATH = Path('openspec/specs')
OPENSPEC_CAPABILITY_REGISTRY_PATH = OPENSPEC_CAPABILITY_PROFILES_GLOB
load_openspec_capability_registry = load_openspec_capability_profiles
validate_capability_registry = validate_capability_profiles
