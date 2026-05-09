"""MCP assembly constants.

Responsibility: Define schema and key tokens for MCP assembly loading.
Usage: Import constants from assembly load, model, and normalization modules.
Boundary: Constants only; no config IO or normalization logic.
"""

# ============================================================================
# Types and Constants
# ============================================================================

ASSEMBLY_SCHEMA_VERSION = 1
_CARDINALITY_ONE = 'one'
_CARDINALITY_OPTIONAL = 'optional'
CAPABILITY_CARDINALITIES = (_CARDINALITY_ONE, _CARDINALITY_OPTIONAL)
ASSEMBLY_TOP_LEVEL_KEYS = (
    'aliases',
    'capabilities',
    'capability_order',
    'components',
    'contract_profiles',
    'default_profile',
    'gate',
    'gate_stages',
    'profiles',
    'providers',
    'schema_version',
)
REQUIRED_ASSEMBLY_TOP_LEVEL_KEYS = (
    'aliases',
    'capabilities',
    'capability_order',
    'components',
    'default_profile',
    'gate',
    'gate_stages',
    'profiles',
    'providers',
    'schema_version',
)
ASSEMBLY_PROVIDER_KEYS = (
    'components',
    'description',
    'required_env',
)
ASSEMBLY_PROFILE_KEYS = (
    'description',
    'extends',
    'providers',
)
ASSEMBLY_GATE_KEYS = (
    'base',
    'profile',
    'provider',
)
ASSEMBLY_GATE_STAGE_EDIT_KEYS = (
    'add',
    'remove',
)
