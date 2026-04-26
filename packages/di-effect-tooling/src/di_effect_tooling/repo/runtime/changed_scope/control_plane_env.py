"""Runtime control-plane env groupings.

Responsibility: expose runtime-specific control-plane env groupings only.
Usage: import from runtime consumers that need grouped env sets.
Boundary: group canonical process-layer env tokens without re-owning transport or authority semantics.
"""

from typing import Mapping
from typing import Optional

import di_effect_tooling.process.control_plane_authority as control_plane_authority
import di_effect_tooling.process.control_plane_env as process_control_plane_env

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ALL_CONTROL_PLANE_MANIFEST_ENV_NAMES',
    'ALL_CONTROL_PLANE_TRANSPORT_ENV_NAMES',
    'CONTROL_PLANE_MANIFEST_ENV_NAMES',
    'CONTROL_PLANE_TRANSPORT_ENV_NAMES',
    'CONTROL_PLANE_VALUE_ENV_NAMES',
    'LEGACY_CONTROL_PLANE_MANIFEST_ENV_NAMES',
    'SHADOW_SUPPRESSED_CONTROL_PLANE_ENV_NAMES',
    'SHADOW_SUPPRESSED_MANIFEST_ENV_NAMES',
    'SKILL_ACTIVATION_TRANSPORT_ENV_NAMES',
    'canonical_changed_scope_authority',
    'changed_scope_authority_env_name',
    'governance_facts_manifest_env_name',
]

# ============================================================================
# Types and Constants
# ============================================================================

LEGACY_CONTROL_PLANE_MANIFEST_ENV_NAMES = (process_control_plane_env.CHANGED_FILES_MANIFEST_ENV,)
CONTROL_PLANE_MANIFEST_ENV_NAMES = (
    process_control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV,
    process_control_plane_env.ACTIVE_SKILL_MANIFEST_ENV,
)
ALL_CONTROL_PLANE_MANIFEST_ENV_NAMES = (
    *LEGACY_CONTROL_PLANE_MANIFEST_ENV_NAMES,
    *CONTROL_PLANE_MANIFEST_ENV_NAMES,
)
SKILL_ACTIVATION_TRANSPORT_ENV_NAMES = (
    process_control_plane_env.ACTIVE_SKILL_MANIFEST_ENV,
    process_control_plane_env.ACTIVE_SKILL_NAMES_ENV,
)
CONTROL_PLANE_VALUE_ENV_NAMES = (
    process_control_plane_env.ACTIVE_SKILL_NAMES_ENV,
    process_control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV,
)
CONTROL_PLANE_TRANSPORT_ENV_NAMES = (
    *CONTROL_PLANE_MANIFEST_ENV_NAMES,
    *CONTROL_PLANE_VALUE_ENV_NAMES,
)
ALL_CONTROL_PLANE_TRANSPORT_ENV_NAMES = (
    *ALL_CONTROL_PLANE_MANIFEST_ENV_NAMES,
    *CONTROL_PLANE_VALUE_ENV_NAMES,
)
SHADOW_SUPPRESSED_CONTROL_PLANE_ENV_NAMES = (
    *LEGACY_CONTROL_PLANE_MANIFEST_ENV_NAMES,
    *SKILL_ACTIVATION_TRANSPORT_ENV_NAMES,
)
SHADOW_SUPPRESSED_MANIFEST_ENV_NAMES = (
    *LEGACY_CONTROL_PLANE_MANIFEST_ENV_NAMES,
    process_control_plane_env.ACTIVE_SKILL_MANIFEST_ENV,
)


def changed_scope_authority_env_name() -> str:
    """Return the canonical changed-scope authority env token name."""
    return process_control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV


def governance_facts_manifest_env_name() -> str:
    """Return the canonical governance-facts manifest env token name."""
    return process_control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV


def canonical_changed_scope_authority(
    *,
    authority: object = None,
    governance_facts_manifest: object = None,
    env: Optional[Mapping[str, str]] = None,
) -> str:
    """Return the canonical changed-scope authority token for one binding set."""
    return control_plane_authority.canonical_changed_scope_authority(
        authority=authority,
        governance_facts_manifest=governance_facts_manifest,
        env=env,
    )
