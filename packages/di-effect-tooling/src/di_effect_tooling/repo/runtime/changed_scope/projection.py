"""Canonical changed-scope env-projection helpers.

Responsibility: project canonical governance-facts changed-scope bindings into child-process argv
and temporary env scopes.
Usage: import from runtime code that launches child processes with canonical changed-scope
transport bindings.
Boundary: canonical governance-facts env projection only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Iterator
from collections.abc import MutableMapping
from contextlib import contextmanager

import di_effect_tooling.process.control_plane_authority as control_plane_authority
import di_effect_tooling.process.control_plane_env as control_plane_env

from .binding.control import clear_changed_scope_authority_env
from .binding.manifests import clear_governance_facts_manifest_env

# ============================================================================
# Public API
# ============================================================================


def append_governance_facts_env_args(
    env_args: list[str],
    *,
    governance_facts_manifest: str = '',
) -> None:
    """Append canonical Docker env args for governance-facts changed-scope transport."""
    for name, value in governance_facts_env_bindings(
        governance_facts_manifest=governance_facts_manifest
    ):
        env_args.extend(['-e', f'{name}={value}'])


def governance_facts_env_bindings(
    *,
    governance_facts_manifest: str = '',
) -> tuple[tuple[str, str], ...]:
    """Return canonical governance-facts changed-scope env bindings."""
    manifest_token = str(governance_facts_manifest or '').strip()
    if not manifest_token:
        return ()
    return tuple(control_plane_authority.governance_facts_binding_env(manifest_token).items())


@contextmanager
def without_governance_facts_control_plane_env(
    env: MutableMapping[str, str] | None = None,
) -> Iterator[None]:
    """Temporarily clear canonical changed-scope env bindings and restore them on exit."""
    env_mapping = os.environ if env is None else env
    previous_noncanonical = _take_noncanonical_changed_manifest_env(env_mapping)
    previous_governance = clear_governance_facts_manifest_env(env_mapping)
    previous_authority = clear_changed_scope_authority_env(env_mapping)
    try:
        yield
    finally:
        _restore_env_value(
            env_mapping,
            env_name=control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV,
            value=previous_authority,
        )
        _restore_env_value(
            env_mapping,
            env_name=control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV,
            value=previous_governance,
        )
        for env_name, value in previous_noncanonical.items():
            env_mapping[env_name] = value


# ============================================================================
# Private Helpers
# ============================================================================


def _restore_env_value(
    env: MutableMapping[str, str],
    *,
    env_name: str,
    value: str | None,
) -> None:
    env.pop(env_name, None)
    if value is not None:
        env[env_name] = value


def _take_noncanonical_changed_manifest_env(
    env: MutableMapping[str, str],
) -> dict[str, str]:
    removed: dict[str, str] = {}
    for env_name in tuple(env):
        if env_name.startswith('DI_EFFECT_CHANGED_') and env_name.endswith('_MANIFEST'):
            removed[env_name] = env.pop(env_name)
    return removed
