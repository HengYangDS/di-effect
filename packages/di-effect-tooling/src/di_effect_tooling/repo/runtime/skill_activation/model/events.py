"""Skill-activation extension events.

Responsibility: emit canonical hook events for contract evaluation and authority resolution.
Usage: import from semantic owner modules after computing canonical report or result surfaces.
Boundary: event projection only; contract loading and authority selection stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.events.constants import SEVERITY_ERROR
from di_effect_core.events.constants import SEVERITY_INFO
from di_effect_core.events.context import event_context
from di_effect_core.events.context import new_scope_id
from di_effect_core.events.envelope import build_event
from di_effect_core.hooks.core import get_global_hooks
from di_effect_core.normalize.tokens.text import text_token
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_tooling.repo.runtime.skill_activation.views.projection import (
    activation_control_plane_fields,
)

# ============================================================================
# Types and Constants
# ============================================================================

_LANE_NAME = 'repo.runtime.skill_activation'
_CONTRACT_EVENT = 'tooling.skill_activation.contracts.evaluated'
_AUTHORITY_EVENT = 'tooling.skill_activation.authority.evaluated'

# ============================================================================
# Public API
# ============================================================================


def emit_contract_report(
    report: ValidationReport,
    *,
    normalized_paths: Sequence[str],
    require_repo_closure: bool,
    policy_path: str,
    contract: Optional[Mapping[str, object]] = None,
) -> ValidationReport:
    """Emit one canonical hook event for contract evaluation and return the report."""
    payload: Dict[str, object] = {
        'ok': report.ok,
        'policy_path': text_token(policy_path),
        'paths': list(normalized_paths),
        'path_count': len(tuple(normalized_paths)),
        'require_repo_closure': bool(require_repo_closure),
        'contract_skill_count': _contract_skill_count(contract),
        'issue_count': len(report.issues),
        'issue_keys': _report_issue_keys(report),
        'issue_codes': _report_issue_codes(report),
    }
    _emit_skill_activation_event(
        name=_CONTRACT_EVENT,
        owner='contracts',
        severity=SEVERITY_INFO if report.ok else SEVERITY_ERROR,
        normalized_paths=normalized_paths,
        payload=payload,
    )
    return report


def emit_authority_result(
    result: Result[RuntimeError, Tuple[Dict[str, object], str]],
    *,
    normalized_paths: Sequence[str],
    authority_required: bool,
) -> Result[RuntimeError, Tuple[Dict[str, object], str]]:
    """Emit one canonical hook event for scope-authority evaluation and return the result."""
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
        activation_payload, activation_source = result.unwrap()
        payload.update(
            {
                'outcome': 'success',
                'activation_source': activation_source,
                **activation_control_plane_fields(
                    activation_payload,
                    activation_source=activation_source,
                ),
                'unmatched_paths': _payload_list(
                    activation_payload,
                    field='unmatched_paths',
                ),
            }
        )
    _emit_skill_activation_event(
        name=_AUTHORITY_EVENT,
        owner='authority',
        severity=severity,
        normalized_paths=normalized_paths,
        payload=payload,
    )
    return result


# ============================================================================
# Private Helpers
# ============================================================================


def _emit_skill_activation_event(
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
                tags=('tooling', 'skill_activation', owner),
            )
        )


def _correlation_id(owner: str, normalized_paths: Sequence[str]) -> str:
    scope_token = '|'.join(normalized_paths) if normalized_paths else '<repo>'
    return f'skill_activation.{owner}:{scope_token}'


def _contract_skill_count(contract: Optional[Mapping[str, object]]) -> int:
    if not isinstance(contract, Mapping):
        return 0
    rows = contract.get('skills')
    return len(rows) if isinstance(rows, tuple) else 0


def _report_issue_keys(report: ValidationReport) -> list:
    return _unique_tokens(entry.key for entry in report.issues)


def _report_issue_codes(report: ValidationReport) -> list:
    return _unique_tokens(entry.code for entry in report.issues)


def _unique_tokens(values: Iterable[object]) -> list:
    items = []
    seen = set()
    for raw_value in values:
        token = text_token(raw_value)
        if not token or token in seen:
            continue
        seen.add(token)
        items.append(token)
    return items


def _payload_list(payload: Mapping[str, object], *, field: str) -> list:
    value = payload.get(field)
    return list(value) if isinstance(value, list) else []
