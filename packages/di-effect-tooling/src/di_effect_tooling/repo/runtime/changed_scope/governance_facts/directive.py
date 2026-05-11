"""Governance-facts directive authority resolution."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.process.control_plane_authority as control_plane_authority
import di_effect_tooling.process.control_plane_env as control_plane_env
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_tooling.repo.control_plane.directives import load_active_command_plane_directive
from di_effect_tooling.repo.control_plane.directives import (
    normalize_command_plane_directive_payload,
)
from di_effect_tooling.repo.runtime.changed_scope.events import emit_directive_result
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest import (
    load_governance_facts_control_plane_facts,
)
from di_effect_tooling.repo.runtime.skill_activation.model.scope import normalize_paths

# ============================================================================
# Public API
# ============================================================================


def resolve_governance_directive_for_scope(
    root: Path,
    *,
    paths: Sequence[object],
    env: Optional[Mapping[str, str]] = None,
) -> Tuple[Dict[str, object], str]:
    """Return directive facts for one scope, preferring matching governance facts."""
    result = resolve_governance_directive_for_scope_result(
        root,
        paths=paths,
        env=env,
    )
    if isinstance(result, Failure):
        error = result.error
        if isinstance(error, BaseException):
            raise error
        raise TypeError(str(error))
    return result.unwrap()


def resolve_governance_directive_for_scope_result(
    root: Path,
    *,
    paths: Sequence[object],
    env: Optional[Mapping[str, str]] = None,
) -> Result[RuntimeError, Tuple[Dict[str, object], str]]:
    """Resolve directive facts for one scope while keeping fail-closed errors in Result."""
    normalized_paths = normalize_paths(paths)
    authority_required = control_plane_authority.governance_facts_authority_required(env=env)
    active_directive = load_active_command_plane_directive(root)
    directive_result = matched_governance_directive_result(
        governance_facts=load_governance_facts_control_plane_facts(root, env=env),
        normalized_paths=normalized_paths,
        active_directive=active_directive,
    )
    if directive_result is None:
        directive_result = fallback_governance_directive_result(
            active_directive=active_directive,
            authority_required=authority_required,
        )
    return emit_directive_result(
        directive_result,
        normalized_paths=normalized_paths,
        authority_required=authority_required,
    )


def matched_governance_directive_result(
    *,
    governance_facts: Optional[Mapping[str, object]],
    normalized_paths: Sequence[str],
    active_directive: Mapping[str, object],
) -> Optional[Result[RuntimeError, Tuple[Dict[str, object], str]]]:
    """Return a matched directive result when governance facts are authoritative."""
    if governance_facts is None:
        return None
    raw_paths = governance_facts.get('paths')
    if not isinstance(raw_paths, list) or normalize_paths(raw_paths) != tuple(normalized_paths):
        return None
    if not directive_matches_active_payload(governance_facts, active_directive):
        return None
    return Result.success(
        (
            normalize_command_plane_directive_payload(active_directive),
            'governance_facts_manifest',
        )
    )


def fallback_governance_directive_result(
    *,
    active_directive: Mapping[str, object],
    authority_required: bool,
) -> Result[RuntimeError, Tuple[Dict[str, object], str]]:
    """Return the fallback directive authority result when no manifest match is usable."""
    if authority_required:
        return Result.failure(
            RuntimeError(
                governance_directive_authority_issue(active_directive=active_directive),
            )
        )
    return Result.success((dict(active_directive), 'tracked_active_directive'))


def directive_matches_active_payload(
    payload: Mapping[str, object],
    active_directive: Mapping[str, object],
) -> bool:
    """Return whether one directive payload acknowledges the active directive revision."""
    directive_id = str(payload.get('directive_id') or '').strip()
    revision = int_token(payload.get('revision') or payload.get('directive_revision'))
    active_revision = int_token(active_directive.get('revision'))
    return bool(
        directive_id
        and directive_id == str(active_directive.get('directive_id') or '').strip()
        and revision == active_revision
    )


def governance_directive_authority_issue(*, active_directive: Mapping[str, object]) -> str:
    """Return one stable error for missing or stale directive facts under authority."""
    directive_id = str(active_directive.get('directive_id') or '').strip() or 'active directive'
    revision = int_token(active_directive.get('revision'))
    return (
        'front-loaded governance facts with active directive acknowledgement are required; '
        f'bind {control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV} for {directive_id}@{revision}'
    )
