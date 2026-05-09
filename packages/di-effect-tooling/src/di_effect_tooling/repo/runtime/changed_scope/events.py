"""Changed-scope extension events.

Responsibility: emit canonical hook events for directive and governance-facts evaluation.
Usage: import from changed-scope owner modules after computing canonical result surfaces.
Boundary: event projection only; authority selection and payload construction stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_core.events.constants import SEVERITY_ERROR
from di_effect_core.events.constants import SEVERITY_INFO
from di_effect_core.events.context import event_context
from di_effect_core.events.context import new_scope_id
from di_effect_core.events.envelope import build_event
from di_effect_core.hooks.core import get_global_hooks
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_tooling.runtime.shape import int_value

from .governance_facts.payload import governance_facts_control_plane_fields

# ============================================================================
# Types and Constants
# ============================================================================

_LANE_NAME = 'repo.runtime.changed_scope'
_DIRECTIVE_EVENT = 'tooling.changed_scope.directive.evaluated'
_GOVERNANCE_FACTS_EVENT = 'tooling.changed_scope.governance_facts.evaluated'

# ============================================================================
# Public API
# ============================================================================


def emit_directive_result(
    result: Result[RuntimeError, Tuple[Dict[str, object], str]],
    *,
    normalized_paths: Sequence[str],
    authority_required: bool,
) -> Result[RuntimeError, Tuple[Dict[str, object], str]]:
    """Emit one canonical hook event for directive authority evaluation."""
    payload: Dict[str, object] = {
        'paths': list(normalized_paths),
        'path_count': len(tuple(normalized_paths)),
        'authority_required': bool(authority_required),
    }
    severity = SEVERITY_INFO
    if isinstance(result, Failure):
        error = result.error
        payload.update(
            {
                'outcome': 'failure',
                'error': str(error),
                'error_type': type(error).__name__,
            }
        )
        severity = SEVERITY_ERROR
    else:
        directive_payload, directive_source = result.unwrap()
        payload.update(
            {
                'outcome': 'success',
                'directive_source': directive_source,
                'directive_id': str(directive_payload.get('directive_id') or '').strip(),
                'directive_revision': int_value(directive_payload.get('revision'), default=0),
            }
        )
    _emit_changed_scope_event(
        name=_DIRECTIVE_EVENT,
        owner='directive',
        severity=severity,
        normalized_paths=normalized_paths,
        payload=payload,
    )
    return result


def emit_governance_facts_result(
    result: Result[RuntimeError, Tuple[Dict[str, object], str, str, str]],
    *,
    normalized_paths: Sequence[str],
) -> Result[RuntimeError, Tuple[Dict[str, object], str, str, str]]:
    """Emit one canonical hook event for governance-facts authority evaluation."""
    payload: Dict[str, object] = {
        'paths': list(normalized_paths),
        'path_count': len(tuple(normalized_paths)),
    }
    severity = SEVERITY_INFO
    if isinstance(result, Failure):
        error = result.error
        payload.update(
            {
                'outcome': 'failure',
                'error': str(error),
                'error_type': type(error).__name__,
            }
        )
        severity = SEVERITY_ERROR
    else:
        governance_facts, governance_facts_source, activation_source, directive_source = (
            result.unwrap()
        )
        payload.update(
            {
                'outcome': 'success',
                **governance_facts_control_plane_fields(
                    governance_facts,
                    governance_facts_source=governance_facts_source,
                    activation_source=activation_source,
                    directive_source=directive_source,
                ),
            }
        )
    _emit_changed_scope_event(
        name=_GOVERNANCE_FACTS_EVENT,
        owner='governance_facts',
        severity=severity,
        normalized_paths=normalized_paths,
        payload=payload,
    )
    return result


# ============================================================================
# Private Helpers
# ============================================================================


def _emit_changed_scope_event(
    *,
    name: str,
    owner: str,
    severity: str,
    normalized_paths: Sequence[str],
    payload: Mapping[str, object],
) -> None:
    hooks = get_global_hooks()
    if not hooks.has_listeners():
        return
    with event_context(
        correlation_id=_correlation_id(owner, normalized_paths),
        scope_id=new_scope_id(),
    ):
        hooks.emit_event(
            build_event(
                name,
                severity=severity,
                payload=payload,
                context={
                    'lane': _LANE_NAME,
                    'owner': owner,
                },
                tags=('tooling', 'changed_scope', owner),
            )
        )


def _correlation_id(owner: str, normalized_paths: Sequence[str]) -> str:
    scope_token = '|'.join(normalized_paths) if normalized_paths else '<repo>'
    return f'changed_scope.{owner}:{scope_token}'
