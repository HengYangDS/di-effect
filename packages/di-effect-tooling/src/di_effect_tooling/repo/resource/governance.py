"""Resource governance rule helpers.

Responsibility: load resource location and URI governance rules from policy TOML.
Usage: import constants in resource runtime and check resource-bearing repo files.
Boundary: parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_int_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_object_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    RESOURCE_LOCATION_SUFFIXES: tuple[str, ...]
    RESOURCE_LOCATION_PACKS_ROOT: Path
    RESOURCE_LOCATION_REGISTRY_PATH: Path
    RESOURCE_LOCATION_ALLOWED_NON_PACK_PREFIXES: tuple[str, ...]
    RESOURCE_LOCATION_MIN_PACK_PARTS: int
    RESOURCE_URI_SCAN_SUFFIXES: tuple[str, ...]
    RESOURCE_URI_ALLOWED_TEST_ORGS: tuple[str, ...]
    RESOURCE_URI_REGISTRY_PATH: Path

# ============================================================================
# Types and Constants
# ============================================================================

RESOURCE_RULES_POLICY_ENV = 'DI_EFFECT_RESOURCE_RULES_POLICY_PATH'
RESOURCE_RULES_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/resource_rules.toml')
RESOURCE_RULES_POLICY_PATH = RESOURCE_RULES_POLICY_DEFAULT_PATH.as_posix()
_RESOURCE_LOCATION_TUPLE_BINDINGS = (
    ('RESOURCE_LOCATION_SUFFIXES', 'suffixes'),
    ('RESOURCE_LOCATION_ALLOWED_NON_PACK_PREFIXES', 'allowed_non_pack_prefixes'),
)
_RESOURCE_LOCATION_PATH_BINDINGS = (
    ('RESOURCE_LOCATION_PACKS_ROOT', 'packs_root'),
    ('RESOURCE_LOCATION_REGISTRY_PATH', 'registry_path'),
)
_RESOURCE_LOCATION_INT_BINDINGS = (('RESOURCE_LOCATION_MIN_PACK_PARTS', 'min_pack_parts', 1),)
_RESOURCE_URI_TUPLE_BINDINGS = (
    ('RESOURCE_URI_SCAN_SUFFIXES', 'scan_suffixes'),
    ('RESOURCE_URI_ALLOWED_TEST_ORGS', 'allowed_test_orgs'),
)
_RESOURCE_URI_PATH_BINDINGS = (('RESOURCE_URI_REGISTRY_PATH', 'registry_path'),)
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'RESOURCE_LOCATION_SUFFIXES',
    'RESOURCE_LOCATION_PACKS_ROOT',
    'RESOURCE_LOCATION_REGISTRY_PATH',
    'RESOURCE_LOCATION_ALLOWED_NON_PACK_PREFIXES',
    'RESOURCE_LOCATION_MIN_PACK_PARTS',
    'RESOURCE_URI_SCAN_SUFFIXES',
    'RESOURCE_URI_ALLOWED_TEST_ORGS',
    'RESOURCE_URI_REGISTRY_PATH',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(namespace: dict, payload: dict) -> None:
    module_globals = namespace
    locations = payload['locations']
    bind_string_tuple_fields(
        module_globals,
        locations,
        section='locations',
        bindings=_RESOURCE_LOCATION_TUPLE_BINDINGS,
    )
    bind_path_object_fields(
        module_globals,
        locations,
        section='locations',
        bindings=_RESOURCE_LOCATION_PATH_BINDINGS,
    )
    bind_int_fields(
        module_globals,
        locations,
        section='locations',
        bindings=_RESOURCE_LOCATION_INT_BINDINGS,
    )

    uris = payload['uris']
    bind_string_tuple_fields(
        module_globals,
        uris,
        section='uris',
        bindings=_RESOURCE_URI_TUPLE_BINDINGS,
    )
    bind_path_object_fields(
        module_globals,
        uris,
        section='uris',
        bindings=_RESOURCE_URI_PATH_BINDINGS,
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=RESOURCE_RULES_POLICY_ENV,
    default_rel=RESOURCE_RULES_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
