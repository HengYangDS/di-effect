"""Collaboration-arbitration checks for agent directives.

Responsibility: validate the machine contract that keeps same-surface peer-change arbitration agent-owned.
Usage: call from directive policy orchestration for active command-plane directives.
Boundary: directive payload inspection only; no runtime coordination mutation or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.projections.rules import (
    collect_missing_rules_projection_issues,
)

# ============================================================================
# Types and Constants
# ============================================================================

_REQUIRED_VALUES = {
    'decision_authority': 'agent-owned',
    'default_resolution': 'evaluate-then-absorb-compatible-peer-changes',
}
_REQUIRED_TOKENS = {
    'required_sequence': (
        'detect-peer-change',
        'evaluate-against-tao-ssot-and-policy',
        'accept-compatible-direction',
        'integrate-without-overwriting-peer-work',
        'record-evidence',
    ),
    'ask_user_only_when': (
        'overwrite',
        'mutually exclusive',
        'insufficient',
        'security',
    ),
    'evidence_required': (
        'diff',
        'SSOT',
        'gate',
    ),
    'forbidden_patterns': (
        'ask the Human',
        'pause only',
        'overwrite peer',
        'wrapper',
    ),
}
_RULE_TOKENS = (
    'collaboration arbitration',
    'agents own the default technical decision',
)

# ============================================================================
# Public API
# ============================================================================


def collect_collaboration_arbitration_issues(
    rel_path: Path,
    payload: Mapping[str, object],
    rules_text: str,
    *,
    directive_id: str,
) -> List[str]:
    """Collect collaboration-arbitration contract issues for one directive payload."""
    if payload.get('directive_id') != directive_id:
        return []
    contract = _mapping_at(payload, ('runtime_projection', 'collaboration_arbitration'))
    if contract is None:
        return [f'{rel_path.as_posix()}: missing runtime_projection.collaboration_arbitration']
    issues: List[str] = []
    issues.extend(_value_issues(rel_path, contract))
    issues.extend(_token_issues(rel_path, contract))
    issues.extend(_rules_projection_issues(rel_path, rules_text))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _value_issues(rel_path: Path, contract: Mapping[str, object]) -> List[str]:
    issues: List[str] = []
    for field, expected_value in _REQUIRED_VALUES.items():
        if _optional_string(contract.get(field)) != expected_value:
            issues.append(
                f'{rel_path.as_posix()}: runtime_projection.collaboration_arbitration.{field} must be {expected_value}'
            )
    return issues


def _token_issues(rel_path: Path, contract: Mapping[str, object]) -> List[str]:
    issues: List[str] = []
    for field, expected_tokens in _REQUIRED_TOKENS.items():
        values = _string_sequence(contract.get(field))
        missing = [
            token for token in expected_tokens if not _sequence_contains_token(values, token)
        ]
        if missing:
            issues.append(
                '{}: runtime_projection.collaboration_arbitration.{} missing {}'.format(
                    rel_path.as_posix(),
                    field,
                    ', '.join(missing),
                )
            )
    return issues


def _rules_projection_issues(rel_path: Path, rules_text: str) -> List[str]:
    return collect_missing_rules_projection_issues(
        rel_path,
        projection_name='collaboration arbitration',
        required_tokens=_RULE_TOKENS,
        rules_text=rules_text,
    )


def _mapping_at(
    payload: Mapping[str, object],
    keys: Sequence[str],
) -> Optional[Mapping[str, object]]:
    current: object = payload
    for key in keys:
        if not isinstance(current, Mapping):
            return None
        current = cast(Mapping[str, object], current).get(key)
    if isinstance(current, Mapping):
        return cast(Mapping[str, object], current)
    return None


def _string_sequence(value: object) -> Tuple[str, ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(item.strip() for item in value if isinstance(item, str) and item.strip())


def _sequence_contains_token(values: Sequence[str], token: str) -> bool:
    normalized_token = token.lower()
    return any(normalized_token in value.lower() for value in values)


def _optional_string(value: object) -> str:
    if isinstance(value, str):
        return value.strip()
    return ''
