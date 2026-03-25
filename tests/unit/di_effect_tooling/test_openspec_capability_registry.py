"""Compatibility tests for di_effect_tooling.repo.openspec_capability_registry."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo import openspec_capability_profiles as profiles_module
from di_effect_tooling.repo import openspec_capability_registry as registry_module

# ============================================================================
# Tests
# ============================================================================


def test_registry_module_reexports_profile_types_and_helpers() -> None:
    assert registry_module.CapabilityRegistryEntry is profiles_module.CapabilityProfile
    assert (
        registry_module.load_openspec_capability_registry
        is profiles_module.load_openspec_capability_profiles
    )
    assert (
        registry_module.validate_capability_registry is profiles_module.validate_capability_profiles
    )
    assert registry_module.capability_alias_map is profiles_module.capability_alias_map
    assert registry_module.load_capability_families is profiles_module.load_capability_families
