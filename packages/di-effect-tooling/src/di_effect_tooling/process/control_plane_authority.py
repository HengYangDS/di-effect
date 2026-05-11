"""Control-plane authority semantics.

Responsibility: derive changed-scope authority and binding semantics from canonical control-plane env state.
Usage: import from runtime surfaces that need authority decisions or governance-facts transport bindings.
Boundary: authority/binding semantics only; raw env tokens and values live in process.control_plane_env.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import MutableMapping
from typing import Optional
from typing import Tuple

import di_effect_tooling.process.control_plane_env as control_plane_env

# ============================================================================
# Public API
# ============================================================================


def governance_facts_binding_env(manifest_path: object) -> Dict[str, str]:
    """Return canonical governance-facts transport bindings for one manifest path."""
    manifest_token = _normalized_token(manifest_path)
    if not manifest_token:
        return {}
    return {
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: manifest_token,
        control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: (
            control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY
        ),
    }


def governance_facts_authoritative(
    *,
    authority: object = None,
    governance_facts_manifest: object = None,
    env: Optional[Mapping[str, str]] = None,
) -> bool:
    """Return whether governance facts currently own changed-scope authority."""
    authority_token, manifest_token = _resolve_changed_scope_authority_inputs(
        authority=authority,
        governance_facts_manifest=governance_facts_manifest,
        env=env,
    )
    return bool(
        manifest_token
        or authority_token == control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY
    )


def governance_facts_authority_required(
    env: Optional[Mapping[str, str]] = None,
) -> bool:
    """Return whether the env requires governance-facts as changed-scope authority."""
    return (
        control_plane_env.changed_scope_authority_value(env=env)
        == control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY
    )


def canonical_changed_scope_authority(
    *,
    authority: object = None,
    governance_facts_manifest: object = None,
    env: Optional[Mapping[str, str]] = None,
) -> str:
    """Return the canonical changed-scope authority token for one binding set."""
    authority_token, manifest_token = _resolve_changed_scope_authority_inputs(
        authority=authority,
        governance_facts_manifest=governance_facts_manifest,
        env=env,
    )
    if governance_facts_authoritative(
        authority=authority_token,
        governance_facts_manifest=manifest_token,
    ):
        return control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY
    return authority_token


def clear_noncanonical_changed_manifest_fields(payload: MutableMapping[str, object]) -> None:
    """Drop noncanonical changed-manifest payload fields from one public projection mapping."""
    for key in tuple(payload):
        if key.startswith('changed_') and key.endswith('_manifest'):
            payload.pop(key, None)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_changed_scope_authority_inputs(
    *,
    authority: object,
    governance_facts_manifest: object,
    env: Optional[Mapping[str, str]],
) -> Tuple[str, str]:
    authority_token = _normalized_token(authority)
    manifest_token = _normalized_token(governance_facts_manifest)
    if authority is None:
        authority_token = control_plane_env.changed_scope_authority_value(env=env)
    if governance_facts_manifest is None:
        manifest_token = control_plane_env.governance_facts_manifest_value(env=env)
    return authority_token, manifest_token


def _normalized_token(value: object) -> str:
    return str(value or '').strip()
