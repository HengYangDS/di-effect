"""OpenSpec capability-profile source constants."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_CAPABILITY_PROFILE_FILENAME = 'capability.toml'
OPENSPEC_CAPABILITY_PROFILES_GLOB = 'openspec/specs/*/capability.toml'
OPENSPEC_CAPABILITY_FAMILIES_PATH = Path('openspec/specs/families.toml')
