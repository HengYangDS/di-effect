"""Governance-facts scope resolution."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.safe import attempt
from di_effect_tooling.repo.runtime.changed_scope.events import emit_governance_facts_result
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.directive import (
    resolve_governance_directive_for_scope_result,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload import (
    build_governance_facts_payload,
)
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload import (
    governance_facts_control_plane_fields,
)
from di_effect_tooling.repo.runtime.skill_activation.model.scope import normalize_paths

# ============================================================================
# Public API
# ============================================================================


def resolve_governance_facts_for_scope(
    root: Path,
    *,
    paths: Sequence[object],
    env: Optional[Mapping[str, str]] = None,
) -> Tuple[Dict[str, object], str, str, str]:
    """Return full governance facts for one scope plus unified and component sources."""
    result = resolve_governance_facts_for_scope_result(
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


def resolve_governance_facts_for_scope_result(
    root: Path,
    *,
    paths: Sequence[object],
    env: Optional[Mapping[str, str]] = None,
) -> Result[RuntimeError, Tuple[Dict[str, object], str, str, str]]:
    """Resolve governance facts for one scope while keeping fail-closed errors in Result."""
    normalized_paths = normalize_paths(paths)
    from di_effect_tooling.repo.runtime.skill_activation.policy.authority import (
        resolve_activation_payload_for_scope_result,
    )

    activation_result = resolve_activation_payload_for_scope_result(
        root,
        paths=normalized_paths,
        env=env,
    )
    if isinstance(activation_result, Failure):
        composed_result = Result.failure(activation_result.error)
    else:
        composed_result = compose_governance_facts_result(
            root,
            normalized_paths=normalized_paths,
            activation_resolution=activation_result.unwrap(),
            env=env,
        )
    return emit_governance_facts_result(
        composed_result,
        normalized_paths=normalized_paths,
    )


def resolve_governance_facts_control_plane_facts_for_scope(
    root: Path,
    *,
    paths: Sequence[object],
    env: Optional[Mapping[str, str]] = None,
) -> Dict[str, object]:
    """Resolve canonical governance-facts control-plane facts for one explicit scope."""
    governance_facts, governance_facts_source, activation_source, directive_source = (
        resolve_governance_facts_for_scope(
            root,
            paths=paths,
            env=env,
        )
    )
    return governance_facts_control_plane_fields(
        governance_facts,
        governance_facts_source=governance_facts_source,
        activation_source=activation_source,
        directive_source=directive_source,
    )


def matched_governance_facts_result(
    root: Path,
    *,
    normalized_paths: Sequence[str],
    env: Optional[Mapping[str, str]],
) -> Optional[Result[RuntimeError, Tuple[Dict[str, object], str, str, str]]]:
    """Return a matched governance-facts result when the bound manifest is authoritative."""
    from di_effect_tooling.repo.runtime.skill_activation.policy.authority import (
        resolve_activation_payload_for_scope_result,
    )

    activation_result = resolve_activation_payload_for_scope_result(
        root,
        paths=normalized_paths,
        env=env,
    )
    if isinstance(activation_result, Failure):
        return Result.failure(activation_result.error)
    activation_payload, activation_source = activation_result.unwrap()
    if activation_source != 'governance_facts_manifest':
        return None
    directive_result = resolve_governance_directive_for_scope_result(
        root,
        paths=normalized_paths,
        env=env,
    )
    if isinstance(directive_result, Failure):
        return Result.failure(directive_result.error)
    directive_payload, directive_source = directive_result.unwrap()
    if directive_source != 'governance_facts_manifest':
        return None
    return governance_payload_result(
        normalized_paths=normalized_paths,
        activation_payload=activation_payload,
        activation_source=activation_source,
        directive_payload=directive_payload,
        directive_source=directive_source,
        governance_facts_source='governance_facts_manifest',
    )


def compose_governance_facts_result(
    root: Path,
    *,
    normalized_paths: Sequence[str],
    activation_resolution: Tuple[Dict[str, object], str],
    env: Optional[Mapping[str, str]],
) -> Result[RuntimeError, Tuple[Dict[str, object], str, str, str]]:
    """Compose one governance-facts result from canonical activation and directive sources."""
    activation_payload, activation_source = activation_resolution
    directive_result = resolve_governance_directive_for_scope_result(
        root,
        paths=normalized_paths,
        env=env,
    )
    if isinstance(directive_result, Failure):
        return Result.failure(directive_result.error)
    directive_payload, directive_source = directive_result.unwrap()
    governance_facts_source = _governance_facts_source_for_components(
        activation_source=activation_source,
        directive_source=directive_source,
    )
    return governance_payload_result(
        normalized_paths=normalized_paths,
        activation_payload=activation_payload,
        activation_source=activation_source,
        directive_payload=directive_payload,
        directive_source=directive_source,
        governance_facts_source=governance_facts_source,
    )


def governance_payload_result(
    *,
    normalized_paths: Sequence[str],
    activation_payload: Mapping[str, object],
    activation_source: str,
    directive_payload: Mapping[str, object],
    directive_source: str,
    governance_facts_source: str,
) -> Result[RuntimeError, Tuple[Dict[str, object], str, str, str]]:
    """Build one governance-facts payload result from canonical activation and directive inputs."""
    payload_result = attempt(
        build_governance_facts_payload,
        paths=normalized_paths,
        activation_payload=activation_payload,
        directive_payload=directive_payload,
    )
    if isinstance(payload_result, Failure):
        return Result.failure(
            RuntimeError(f'failed to build governance facts payload: {payload_result.error}')
        )
    return Result.success(
        (
            payload_result.unwrap(),
            governance_facts_source,
            activation_source,
            directive_source,
        )
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _governance_facts_source_for_components(
    *,
    activation_source: str,
    directive_source: str,
) -> str:
    if (
        activation_source == 'governance_facts_manifest'
        and directive_source == 'governance_facts_manifest'
    ):
        return 'governance_facts_manifest'
    return 'composed_sources'
