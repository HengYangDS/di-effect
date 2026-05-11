"""Authoritative changed-scope frontloading helpers.

Responsibility: clear stale control-plane residue, materialize canonical governance facts, and bind
one authoritative env for downstream execution.
Usage: import from entrypoints or runtime front doors that must front-load changed scope before
dispatching child work.
Boundary: frontloading and binding only; scope resolution and manifest payload construction stay in
the sibling changed-scope runtime modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import MutableMapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union

import di_effect_tooling.process.control_plane_env as control_plane_env
from di_effect_tooling.repo.runtime.changed_scope.binding.control import bind_active_skill_names_env
from di_effect_tooling.repo.runtime.changed_scope.binding.control import (
    bind_active_skill_obligations_env,
)
from di_effect_tooling.repo.runtime.changed_scope.binding.control import (
    bind_changed_scope_authority_env,
)
from di_effect_tooling.repo.runtime.changed_scope.binding.control import (
    clear_active_skill_names_env,
)
from di_effect_tooling.repo.runtime.changed_scope.binding.control import (
    clear_active_skill_obligations_env,
)
from di_effect_tooling.repo.runtime.changed_scope.binding.control import (
    clear_changed_scope_authority_env,
)
from di_effect_tooling.repo.runtime.changed_scope.binding.manifests import (
    bind_governance_facts_manifest_env,
)
from di_effect_tooling.repo.runtime.changed_scope.binding.manifests import (
    clear_active_skill_manifest_env,
)
from di_effect_tooling.repo.runtime.changed_scope.binding.manifests import (
    clear_governance_facts_manifest_env,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest import (
    load_governance_fact_paths,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest import (
    materialize_resolved_governance_facts_manifest,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.resolution import (
    resolve_governance_facts_control_plane_facts_for_scope,
)
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    materialize_changed_scope_governance_facts,
)
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Public API
# ============================================================================


def clear_changed_scope_control_plane_env(env: MutableMapping[str, str]) -> None:
    """Clear one env mapping of changed-scope and skill-activation transport residue."""
    _clear_noncanonical_changed_manifest_env(env)
    clear_governance_facts_manifest_env(env)
    clear_active_skill_manifest_env(env)
    clear_active_skill_names_env(env)
    clear_active_skill_obligations_env(env)
    clear_changed_scope_authority_env(env)


def bind_frontloaded_governance_facts_env(
    env: MutableMapping[str, str],
    manifest_path: Optional[Union[str, Path]],
    *,
    root: Optional[Path] = None,
) -> None:
    """Bind one governance-facts manifest as the authoritative changed-scope control plane."""
    clear_changed_scope_control_plane_env(env)
    if not str(manifest_path or '').strip():
        return
    bind_governance_facts_manifest_env(env, manifest_path)
    try:
        if root is not None:
            _bind_governance_facts_control_plane_fields(env, root=root)
        bind_changed_scope_authority_env(
            env,
            control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY,
        )
    except (OSError, RuntimeError, TypeError, ValueError):
        clear_changed_scope_control_plane_env(env)
        raise


def materialize_changed_scope_governance_facts_and_bind_env(
    env: MutableMapping[str, str],
    *,
    root: Path,
    output_path: Union[str, Path],
    paths: Sequence[object] = (),
    base: Optional[str] = None,
    head: Optional[str] = None,
    working_tree_scope: bool = False,
    include_untracked: bool = False,
) -> Tuple[Dict[str, object], str]:
    """Materialize one changed-scope governance manifest and bind it authoritatively."""
    payload, manifest_rel = materialize_changed_scope_governance_facts(
        root,
        output_path=output_path,
        paths=paths,
        base=base,
        head=head,
        working_tree_scope=working_tree_scope,
        include_untracked=include_untracked,
    )
    bind_frontloaded_governance_facts_env(env, output_path, root=root)
    return payload, manifest_rel


def materialize_resolved_governance_facts_and_bind_env(
    env: MutableMapping[str, str],
    *,
    root: Path,
    paths: Sequence[object],
    output_path: Union[str, Path],
    enforce_repo_closure: Optional[bool] = None,
) -> Tuple[Dict[str, object], str]:
    """Materialize one already-resolved governance manifest and bind it authoritatively."""
    payload, manifest_rel = materialize_resolved_governance_facts_manifest(
        root,
        paths=paths,
        output_path=output_path,
        enforce_repo_closure=enforce_repo_closure,
    )
    bind_frontloaded_governance_facts_env(env, output_path, root=root)
    return payload, manifest_rel


# ============================================================================
# Private Helpers
# ============================================================================


def _bind_governance_facts_control_plane_fields(
    env: MutableMapping[str, str],
    *,
    root: Path,
) -> None:
    scope = load_governance_fact_paths(root, env=env)
    if scope is None:
        raise RuntimeError(
            'front-loaded governance facts manifest did not resolve any changed scope'
        )
    facts = resolve_governance_facts_control_plane_facts_for_scope(
        root,
        paths=scope,
        env=env,
    )
    active_skill_names = facts.get('active_skill_names')
    bind_active_skill_names_env(
        env,
        string_sequence(active_skill_names),
    )
    activation_obligations = facts.get('activation_obligations')
    normalized_obligations = (
        activation_obligations
        if isinstance(activation_obligations, str)
        else mapping_or_empty(activation_obligations) or None
    )
    bind_active_skill_obligations_env(
        env,
        normalized_obligations,
    )


def _clear_noncanonical_changed_manifest_env(env: MutableMapping[str, str]) -> None:
    for env_name in tuple(env):
        if env_name.startswith('DI_EFFECT_CHANGED_') and env_name.endswith('_MANIFEST'):
            env.pop(env_name, None)
