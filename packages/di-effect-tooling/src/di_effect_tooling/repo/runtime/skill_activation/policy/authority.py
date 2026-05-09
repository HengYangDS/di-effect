"""Skill-activation scope authority and control-plane projection runtime.

Responsibility: resolve activation facts from governance or activation manifests for one scope.
Usage: import from changed-scope, convergence, or evidence surfaces that need authoritative facts.
Boundary: scope-authority selection only; contract loading and manifest construction stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union

import di_effect_tooling.process.control_plane_authority as control_plane_authority
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.safe import attempt
from di_effect_tooling.repo.paths.strings import relative_posix_path
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest import (
    load_governance_facts_payload,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload import (
    governance_activation_payload,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload import (
    governance_fact_paths,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload import (
    governance_facts_match_paths,
)
from di_effect_tooling.repo.runtime.changed_scope.resolution import (
    resolve_governance_facts_manifest_path,
)
from di_effect_tooling.repo.runtime.skill_activation.model.events import emit_authority_result
from di_effect_tooling.repo.runtime.skill_activation.model.payload import load_activation_payload
from di_effect_tooling.repo.runtime.skill_activation.model.payload import (
    normalize_activation_payload,
)
from di_effect_tooling.repo.runtime.skill_activation.model.payload import resolve_activation_payload
from di_effect_tooling.repo.runtime.skill_activation.model.scope import activation_scope_paths
from di_effect_tooling.repo.runtime.skill_activation.model.scope import normalize_paths
from di_effect_tooling.repo.runtime.skill_activation.views.projection import (
    activation_control_plane_fields,
)

# ============================================================================
# Public API
# ============================================================================


def load_activation_control_plane_facts(
    root: Path,
    *,
    manifest_path: Optional[Union[str, Path]] = None,
    env: Optional[Mapping[str, str]] = None,
) -> Dict[str, object]:
    """Load canonical activation summary facts from bound governance or activation manifests."""
    governance_facts = load_governance_facts_payload(root, env=env)
    if governance_facts is not None:
        governance_activation = governance_activation_payload(governance_facts)
        if governance_activation is not None:
            return activation_control_plane_fields(
                governance_activation,
                activation_source='governance_facts_manifest',
            )
    activation_payload = load_activation_payload(root, manifest_path=manifest_path, env=env)
    if activation_payload is None:
        return {}
    return activation_control_plane_fields(
        activation_payload,
        activation_source='manifest',
    )


def resolve_activation_payload_for_scope(
    root: Path,
    *,
    paths: Sequence[object],
    env: Optional[Mapping[str, str]] = None,
) -> Tuple[Dict[str, object], str]:
    """Load activation from env when it matches the scope, otherwise recompute from paths."""
    result = resolve_activation_payload_for_scope_result(
        root,
        paths=paths,
        env=env,
    )
    if isinstance(result, Failure):
        raise _as_base_exception(result.error)
    return result.unwrap()


def resolve_activation_payload_for_scope_result(
    root: Path,
    *,
    paths: Sequence[object],
    env: Optional[Mapping[str, str]] = None,
) -> Result[RuntimeError, Tuple[Dict[str, object], str]]:
    """Resolve activation payload for one scope while keeping fail-closed errors in Result."""
    normalized_paths = activation_scope_paths(paths)
    authority_required = control_plane_authority.governance_facts_authority_required(env=env)
    governance_facts = load_governance_facts_payload(root, env=env)
    governance_result = _governance_facts_activation_result(
        governance_facts,
        normalized_paths,
    )
    if governance_result is not None:
        return emit_authority_result(
            governance_result,
            normalized_paths=normalized_paths,
            authority_required=authority_required,
        )
    if authority_required:
        return emit_authority_result(
            Result.failure(
                RuntimeError(
                    _governance_facts_authority_issue(
                        root,
                        normalized_paths,
                        governance_facts=governance_facts,
                        env=env,
                    )
                )
            ),
            normalized_paths=normalized_paths,
            authority_required=authority_required,
        )
    loaded_payload = load_activation_payload(root, env=env)
    if loaded_payload is not None and _activation_matches_paths(loaded_payload, normalized_paths):
        return emit_authority_result(
            Result.success((loaded_payload, 'manifest')),
            normalized_paths=normalized_paths,
            authority_required=authority_required,
        )
    resolved_result = attempt(resolve_activation_payload, root, paths=normalized_paths)
    if isinstance(resolved_result, Failure):
        return emit_authority_result(
            Result.failure(
                RuntimeError(
                    _activation_resolution_issue(_as_base_exception(resolved_result.error))
                )
            ),
            normalized_paths=normalized_paths,
            authority_required=authority_required,
        )
    return emit_authority_result(
        Result.success((resolved_result.unwrap(), 'resolved_paths')),
        normalized_paths=normalized_paths,
        authority_required=authority_required,
    )


def resolve_activation_control_plane_facts_for_scope(
    root: Path,
    *,
    paths: Sequence[object],
    env: Optional[Mapping[str, str]] = None,
) -> Dict[str, object]:
    """Resolve canonical activation summary facts for one explicit changed scope."""
    activation_payload, activation_source = resolve_activation_payload_for_scope(
        root,
        paths=paths,
        env=env,
    )
    return activation_control_plane_fields(
        activation_payload,
        activation_source=activation_source,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _governance_facts_activation_result(
    governance_facts: Optional[Mapping[str, object]],
    normalized_paths: Sequence[str],
) -> Optional[Result[RuntimeError, Tuple[Dict[str, object], str]]]:
    if governance_facts is None or not governance_facts_match_paths(
        governance_facts,
        normalized_paths,
    ):
        return None
    governance_activation = governance_activation_payload(governance_facts)
    if governance_activation is None:
        return None
    normalized_result = attempt(normalize_activation_payload, governance_activation)
    if isinstance(normalized_result, Failure):
        return Result.failure(
            RuntimeError(
                f'governance-facts activation payload is invalid: {normalized_result.error}'
            )
        )
    return Result.success((normalized_result.unwrap(), 'governance_facts_manifest'))


def _activation_matches_paths(payload: Mapping[str, object], paths: Sequence[object]) -> bool:
    payload_paths = payload.get('paths')
    if not isinstance(payload_paths, list):
        return False
    return tuple(payload_paths) == normalize_paths(paths)


def _governance_facts_authority_issue(
    root: Path,
    normalized_paths: Sequence[str],
    *,
    governance_facts: Optional[Mapping[str, object]],
    env: Optional[Mapping[str, str]],
) -> str:
    manifest_path = resolve_governance_facts_manifest_path(root, env=env, require_file=False)
    if manifest_path is None:
        return (
            'governance-facts authority is required for activation scope resolution but '
            'no authoritative governance-facts manifest is bound for the current scope'
        )
    manifest_token = relative_posix_path(root, manifest_path)
    if governance_facts is None:
        return (
            'governance-facts authority is required for activation scope resolution but '
            f'{manifest_token} did not load a valid governance-facts payload'
        )
    return (
        'governance-facts authority is required for activation scope resolution but '
        f'{manifest_token} covers {_render_scope_paths(governance_fact_paths(governance_facts))} instead of {_render_scope_paths(normalized_paths)}'
    )


def _render_scope_paths(paths: Sequence[str]) -> str:
    items = normalize_paths(paths)
    return ', '.join(items) if items else '<empty>'


def _activation_resolution_issue(error: BaseException) -> str:
    return f'failed to resolve activation payload for scope: {error}'


def _as_base_exception(error: object) -> BaseException:
    if isinstance(error, BaseException):
        return error
    return RuntimeError(str(error))
