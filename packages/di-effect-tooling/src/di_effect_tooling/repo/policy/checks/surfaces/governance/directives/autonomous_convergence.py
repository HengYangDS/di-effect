"""Autonomous convergence directive validation.

Responsibility: validate the machine-readable long-running convergence protocol in active directives.
Usage: import from the agent-directive governance surface.
Boundary: directive payload validation only; task execution and handoff writing stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.projections.rules import (
    collect_missing_rules_projection_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.projections.rules import (
    rules_projection_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_COMMAND_PLANE_DIRECTIVE_ID = 'repo.command_plane_convergence'
_PROTOCOL_PATH = 'runtime_projection.autonomous_convergence_protocol'
_CLOSURE_PROFILE = 'kernel-convergence-closure'
_CLOSURE_COMMAND = build_command_plane_tool_text(
    'policy.run',
    '--profile',
    _CLOSURE_PROFILE,
)
_REQUIRED_PROTOCOL_VALUES = {
    'mode': 'residual-driven-fixpoint',
    'default_stop': 'proof-passes-and-no-repeatable-residual-remains',
    'proof_profile': _CLOSURE_PROFILE,
    'proof_command': _CLOSURE_COMMAND,
}
_REQUIRED_TRUE_FIELDS = ('iteration_report_required',)
_REQUIRED_TEXT_TOKENS = {
    'state_inputs': (
        'strict convergence-volume',
        'convergence-shape',
        'largest positive semantic owners',
        'repeated protocol families',
        'existing semantic owner',
    ),
    'priority_rules': (
        'current proof failure',
        'largest repeatable protocol family',
        'nonsemantic wrappers',
        'existing semantic owner',
        'new owner only for a stable',
    ),
    'rewrite_rules': (
        'collapse repeated protocol families',
        'keep callsites declarative',
        'compress tests',
        'delete stale',
        'invariant',
    ),
    'continue_when': (
        'strict gates',
        'repeatable protocol family',
        'owner net-line budget',
        'same-family callsites',
        'tests duplicate',
    ),
    'ask_user_only_when': ('overwrite', 'mutually exclusive', 'insufficient evidence', 'security'),
    'hardening_required': ('convergence-shape', 'agent-directives', 'fixed phase-name'),
    'recursion_rules': ('proof run', 'next candidate', 'same-family', 'stop predicate'),
}
_RULE_TOKENS = (
    'autonomous convergence timing',
    'runtime_projection.autonomous_convergence_protocol',
    'residual-driven fixpoint',
    'proof_command',
    'do not introduce local wrapper',
)

# ============================================================================
# Public API
# ============================================================================


def build_required_autonomous_convergence_protocol() -> Dict[str, object]:
    """Return the minimal autonomous convergence protocol accepted by governance."""
    payload: Dict[str, object] = dict(_REQUIRED_PROTOCOL_VALUES)
    for field, required_tokens in _REQUIRED_TEXT_TOKENS.items():
        payload[field] = list(required_tokens)
    for field in _REQUIRED_TRUE_FIELDS:
        payload[field] = True
    return payload


def required_autonomous_convergence_rules_projection() -> str:
    """Return the minimal rules text that projects the autonomous convergence protocol."""
    return rules_projection_text('Autonomous convergence timing', _RULE_TOKENS)


def collect_autonomous_convergence_protocol_issues(
    rel_path: Path,
    *,
    directive_id: object,
    protocol: Optional[Mapping[str, object]],
    rules_text: str = '',
) -> List[str]:
    """Collect active-directive issues for the long-running convergence protocol."""
    if directive_id != _COMMAND_PLANE_DIRECTIVE_ID:
        return []
    if protocol is None:
        return [f'{rel_path.as_posix()}: missing {_PROTOCOL_PATH}']
    issues: List[str] = []
    _append_required_value_issues(issues, rel_path, protocol)
    _append_required_true_issues(issues, rel_path, protocol)
    for field, required_tokens in _REQUIRED_TEXT_TOKENS.items():
        _append_missing_sequence_issues(
            issues,
            rel_path,
            field=field,
            missing=_missing_text_tokens(string_sequence(protocol.get(field)), required_tokens),
        )
    issues.extend(_rules_projection_issues(rel_path, rules_text))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _append_required_value_issues(
    issues: List[str],
    rel_path: Path,
    protocol: Mapping[str, object],
) -> None:
    for field, expected in _REQUIRED_PROTOCOL_VALUES.items():
        if protocol.get(field) != expected:
            issues.append(f'{rel_path.as_posix()}: {_PROTOCOL_PATH}.{field} must be {expected}')


def _append_required_true_issues(
    issues: List[str],
    rel_path: Path,
    protocol: Mapping[str, object],
) -> None:
    for field in _REQUIRED_TRUE_FIELDS:
        if protocol.get(field) is not True:
            issues.append(f'{rel_path.as_posix()}: {_PROTOCOL_PATH}.{field} must be true')


def _append_missing_sequence_issues(
    issues: List[str],
    rel_path: Path,
    *,
    field: str,
    missing: Sequence[str],
) -> None:
    if missing:
        issues.append(
            f'{rel_path.as_posix()}: {_PROTOCOL_PATH}.{field} missing {", ".join(missing)}'
        )


def _missing_text_tokens(values: Sequence[str], required_tokens: Sequence[str]) -> List[str]:
    normalized_values = [value.lower() for value in values]
    return [
        token for token in required_tokens if not any(token in value for value in normalized_values)
    ]


def _rules_projection_issues(rel_path: Path, rules_text: str) -> List[str]:
    return collect_missing_rules_projection_issues(
        rel_path,
        projection_name='autonomous convergence',
        required_tokens=_RULE_TOKENS,
        rules_text=rules_text,
    )
