"""Canonical control-plane changed-scope projection semantics.

Responsibility: own the convergence-facing changed-scope payload assembled from governance facts,
bound scope paths, and skill activation facts.
Usage: import from control-plane read models that need one normalized changed-scope payload.
Boundary: repo control-plane projection only; callers provide the checkout root and env mapping.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import di_effect_tooling.process.control_plane_authority as control_plane_authority
from di_effect_core.normalize.projection.execution import project_mapping
from di_effect_core.normalize.projection.model import projection_field
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.paths import path_token
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest import (
    load_governance_facts_control_plane_facts,
)
from di_effect_tooling.repo.runtime.changed_scope.resolution import (
    resolve_active_skill_manifest_path,
)
from di_effect_tooling.repo.runtime.changed_scope.resolution import (
    resolve_governance_facts_manifest_path,
)
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    load_bound_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.skill_activation.policy.authority import (
    load_activation_control_plane_facts,
)
from di_effect_tooling.repo.runtime.skill_activation.policy.authority import (
    resolve_activation_control_plane_facts_for_scope,
)

# ============================================================================
# Types and Constants
# ============================================================================

_PATH_STATE_FIELDS = (
    projection_field('bound', normalizer=bool, default=False),
    projection_field('path', normalizer=path_token, default=''),
    projection_field('exists', normalizer=bool, default=False),
)

# ============================================================================
# Definition Bindings
# ============================================================================

_PATH_PREVIEW_LIMIT = 25

# ============================================================================
# Public API
# ============================================================================


def build_changed_scope_payload(
    root: object,
    *,
    env: Mapping[str, str] | None,
    path_preview_limit: int = _PATH_PREVIEW_LIMIT,
) -> dict[str, Any]:
    """Return one convergence-facing changed-scope payload for a checkout."""
    root_token = str(root or '').strip()
    root_path = Path(root_token) if root_token else Path.cwd()
    env_mapping = os.environ if env is None else env
    governance_manifest = resolve_governance_facts_manifest_path(
        root_path,
        env=env_mapping,
        require_file=False,
    )
    authority = control_plane_authority.canonical_changed_scope_authority(env=env_mapping)
    active_skill_manifest = resolve_active_skill_manifest_path(
        root_path,
        env=env_mapping,
        require_file=False,
    )
    warnings = []
    scope_error = ''
    try:
        changed_scope_paths = list(load_bound_changed_scope_paths(root_path, env=env_mapping) or ())
    except RuntimeError as exc:
        changed_scope_paths = []
        scope_error = str(exc).strip()
        if scope_error:
            warnings.append(scope_error)
    governance_facts = load_governance_facts_control_plane_facts(root_path, env=env_mapping) or {}
    governance_paths = text_tokens(governance_facts.get('paths'), split_commas=True)
    directive_id = text_token(governance_facts.get('directive_id'))
    directive_revision = int_token(governance_facts.get('directive_revision'))
    if governance_facts and governance_manifest is not None and not governance_paths:
        warnings.append('Bound governance-facts manifest does not expose any changed-scope paths.')
    activation_facts, activation_error = _resolve_changed_scope_activation_facts(
        root_path,
        paths=changed_scope_paths,
        env=env_mapping,
    )
    if activation_error:
        warnings.append(activation_error)
    scope_source = 'none'
    if changed_scope_paths:
        scope_source = 'governance_facts_manifest'
    elif scope_error:
        scope_source = 'error'
    return {
        'authority': authority,
        'governance_facts_authority_required': control_plane_authority.governance_facts_authority_required(
            env_mapping
        ),
        'source': scope_source,
        'error': scope_error,
        'paths': changed_scope_paths,
        'paths_preview': changed_scope_paths[:path_preview_limit],
        'directive_id': directive_id,
        'directive_revision': directive_revision,
        'governance_facts_manifest': {
            **_path_state(governance_manifest),
            'valid': bool(governance_facts),
        },
        'active_skill_manifest': _path_state(active_skill_manifest),
        'governance_facts': {
            'valid': bool(governance_facts),
            'schema_version': int_token(governance_facts.get('schema_version')),
            'paths': governance_paths,
            'paths_match_loaded_scope': bool(
                governance_paths and governance_paths == changed_scope_paths
            ),
            'directive_id': directive_id,
            'directive_revision': directive_revision,
        },
        **activation_facts,
        'warnings': text_tokens(warnings),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _path_state(path: Path | None) -> dict[str, Any]:
    return project_mapping(
        {
            'bound': bool(path),
            'path': path_token(path, resolve=True),
            'exists': bool(path and path.is_file()),
        },
        _PATH_STATE_FIELDS,
    )


def _resolve_changed_scope_activation_facts(
    root: Path,
    *,
    paths: Sequence[str],
    env: Mapping[str, str],
) -> tuple[dict[str, object], str]:
    if paths:
        try:
            return (
                resolve_activation_control_plane_facts_for_scope(root, paths=paths, env=env),
                '',
            )
        except (OSError, RuntimeError, TypeError, ValueError) as exc:
            return (
                load_activation_control_plane_facts(root, env=env),
                text_token(exc),
            )
    return load_activation_control_plane_facts(root, env=env), ''
