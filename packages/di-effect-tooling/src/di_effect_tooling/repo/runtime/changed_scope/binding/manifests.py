"""Canonical changed-scope manifest env-binding helpers.

Responsibility: bind and clear canonical manifest-backed changed-scope env names in mutable env
mappings.
Usage: import from repo runtime or policy scope code that writes canonical governance-facts
manifests.
Boundary: canonical governance-facts manifest binding only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import MutableMapping
from typing import Optional
from typing import Union

import di_effect_tooling.process.control_plane_env as control_plane_env

from .control import _bind_env_path
from .control import _clear_env_value

# ============================================================================
# Public API
# ============================================================================


def bind_governance_facts_manifest_env(
    env: MutableMapping[str, str],
    manifest_path: Optional[Union[str, Path]],
) -> None:
    """Project one governance-facts manifest binding into an env mapping."""
    _bind_env_path(
        env,
        env_name=control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV,
        value=manifest_path,
    )


def bind_active_skill_manifest_env(
    env: MutableMapping[str, str],
    manifest_path: Optional[Union[str, Path]],
) -> None:
    """Project one active-skill manifest binding into an env mapping."""
    _bind_env_path(
        env,
        env_name=control_plane_env.ACTIVE_SKILL_MANIFEST_ENV,
        value=manifest_path,
    )


def clear_governance_facts_manifest_env(env: MutableMapping[str, str]) -> Optional[str]:
    """Clear the governance-facts manifest binding and return the previous value."""
    return _clear_env_value(env, control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV)


def clear_active_skill_manifest_env(env: MutableMapping[str, str]) -> Optional[str]:
    """Clear the active-skill manifest binding and return the previous value."""
    return _clear_env_value(env, control_plane_env.ACTIVE_SKILL_MANIFEST_ENV)
